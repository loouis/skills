// Plunging breaker: free-surface water (particles and grid, APIC), trapped air as bubble parcels, landed water as spray.
//
// A solitary wave with a dip ahead of it runs up a smooth reef, throws a lip, lands and traps a tube of air.
// Nothing is shaped by hand. The tank repeats along the crest (y), so its slices can be laid out as a peeling wave.
//
//   c++ -O3 -ffast-math -march=native -std=c++17 -pthread breaker.cpp -o breaker      (-mcpu=native on Apple chips)
//   ./breaker OUTDIR key=value ...                                                    (OUTDIR must exist)
//
// Axes: x towards the shore, y along the crest, z up from the deep floor. Metres and seconds.
// Frame file f####.bin (little endian): 5 ints nx,ny,nz,bubbles,drops; 3 floats cell,time,0; then
//   half phi[nx][ny][nz]   distance to the water surface in cells, negative in water
//   half air[nx][ny][nz]   share of the cell that is bubbles
//   bubbles: 5 floats each (x,y,z,radius,age), then 3 halves each (velocity)
//   drops:   8 floats each (x,y,z,u,v,w,age,drag time); one drop stands for cell^3/8 of water
// Optional: v####.bin (vel=1) same 32-byte head + 3 halves a cell; m####.bin (path=1) 3 halves a cell, mean travel of the
//   water since the start of this run; w####.flow (flow>0) int n, n x 5 floats (tag,x,z,u,w), then u and w of the middle slice.
// Threads: BREAKER_THREADS in the environment, else every core.
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <condition_variable>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <map>
#include <mutex>
#include <string>
#include <thread>
#include <vector>
using namespace std;
typedef float R;
typedef long long L;
// ---- one team of threads for the whole run. Workers wait a moment in a loop before they sleep, because the pressure solver starts hundreds of short jobs a step.
struct Team {
  vector<thread> t;
  mutex m;
  condition_variable cv;
  atomic<uint64_t> gen{0};
  atomic<L> next{0};
  atomic<int> busy{0};
  L end = 0;
  function<void(L)> job;
  bool stop = false;
  Team() {
    const char* e = getenv("BREAKER_THREADS");
    int n = e ? atoi(e) : (int)thread::hardware_concurrency();
    for (int i = 1; i < max(1, n); i++) t.emplace_back([this] { work(); });
  }
  ~Team() {
    {
      lock_guard<mutex> l(m);
      stop = true;
      gen++;
    }
    cv.notify_all();
    for (auto& x : t) x.join();
  }
  void work() {
    uint64_t seen = 0;
    while (true) {
      for (int i = 0; i < 4000 && gen.load(memory_order_acquire) == seen; i++)
        if (i > 200) this_thread::yield();
      if (gen.load(memory_order_acquire) == seen) {
        unique_lock<mutex> l(m);
        cv.wait(l, [&] { return gen.load() != seen; });
      }
      if (stop) return;
      seen = gen.load(memory_order_acquire);
      for (L i; (i = next.fetch_add(1)) < end;) job(i);
      busy.fetch_sub(1, memory_order_release);
    }
  }
  template <class F>
  void run(L a, L b, F& f) {
    if (t.empty() || b - a < 2) {
      for (L i = a; i < b; i++) f(i);
      return;
    }
    {
      lock_guard<mutex> l(m);
      job = [&f](L i) { f(i); };
      end = b;
      next = a;
      busy = (int)t.size();
      gen.fetch_add(1, memory_order_release);
    }
    cv.notify_all();
    for (L i; (i = next.fetch_add(1)) < b;) f(i);
    while (busy.load(memory_order_acquire) > 0) this_thread::yield();
  }
};
Team& team() {
  static Team t;
  return t;
}
template <class F>
void pfor(L a, L b, F f) {
  if (b > a) team().run(a, b, f);
}
// ---- 16-bit floats, so files stay small and every compiler can build this
struct Half {
  uint16_t b = 0;
  Half() {}
  Half(float f) {
    uint32_t x;
    memcpy(&x, &f, 4);
    uint32_t s = x >> 16 & 0x8000u;
    x &= 0x7fffffffu;
    if (x >= 0x47800000u) {
      b = s | 0x7c00u;
      return;
    }
    if (x < 0x38800000u) {
      float a;
      memcpy(&a, &x, 4);
      b = s | (uint16_t)lrintf(a * 16777216.f);
      return;
    }
    uint32_t r = x - 0x38000000u, q = r >> 13, m = r & 0x1fffu;
    if (m > 0x1000u || (m == 0x1000u && (q & 1))) q++;
    b = s | q;
  }
};

static inline R clampf(R x, R a, R b) { return x < a ? a : x > b ? b : x; }
static inline uint32_t hsh(uint32_t x) {
  x ^= x >> 16;
  x *= 0x7feb352dU;
  x ^= x >> 15;
  x *= 0x846ca68bU;
  x ^= x >> 16;
  return x;
}
static inline R rnd(uint32_t& s) {
  s = s * 747796405u + 2891336453u;
  uint32_t w = ((s >> ((s >> 28) + 4)) ^ s) * 277803737u;
  return ((w >> 22) ^ w) * (1.f / 4294967296.f);
}
map<string, double> P = {
    {"dx", 0.1},
    {"Lx", 74},
    {"Ly", 0.4},
    {"Lz", 11},
    {"d", 5.5},
    {"H", 2.6},
    {"x0", 22},
    {"reef0", 33},
    {"slope", 0.22},
    {"shelf", 1.5},
    {"T", 6},
    {"fps", 24},
    {"cfl", 1},
    {"noise", 0.05},
    {"g", 9.81},
    {"kshear", 0.02},
    {"S0", 9},
    {"pv", 0.02},
    {"seed", 1},
    {"tout", 0},
    // air, restart and what is written
    {"rho", 1},
    {"entry", 2},
    {"cj", 0.4},
    {"tfall", 0.3},
    {"sub", 0.25},
    {"ke", 0.25},
    {"l0", 0.15},
    {"U0", 1.5},
    {"disp", 1},
    {"amax", 0.5},
    {"ox", 0},
    {"oz", 0},
    {"tdump", -1},
    {"seedv", 0},
    {"seedlo", 0.5},
    {"seedhi", 1.5},
    {"path", 0},
    {"A", 0},
    {"S", 16},
    {"kt", 0.16},
    // landed water breaks into spray (spray=1); shed = how fast the falling lip loses drops from its edge, per second; cf = how fast the lip's foot runs forward (m/s): airborne water ahead of it has been through the impact and always breaks up; flow = share of water tagged for study
    {"flow", 0},
    {"spray", 1},
    {"hitg", 1.5},
    {"tfly", 0.12},
    {"keep", 2.2},
    {"jit", 0.22},
    {"tbr", 0.06},
    {"shed", 0},
    // vel=1: also save the speed of the water in every cell (v####.bin: same 32-byte head as f####.bin, then 3 halves a cell); needed to carry points on the water
    {"vel", 0}};
string loadf;
int nx, ny, nz;
R h;
L N;
inline L id(int i, int j, int k) { return ((L)i * ny + j) * nz + k; }
inline int wy(int j) { return j < 0 ? j + ny : j >= ny ? j - ny : j; }
R bed(R x) {
  R r0 = P["reef0"], s = P["slope"], top = P["d"] - P["shelf"];
  R t = (x - r0) * s;
  R w = 0.5f;
  auto sp = [&](R a) { return w * log1pf(expf(clampf(a / w, -40, 40))); };
  return top - sp(top - sp(t));
}
// Pt.e: 0..1, how long this water has been in free fall. Pt.s: how far it has travelled since the restart
struct Pt {
  R x, y, z, u, v, w, c[9], e, s[3];
  int tag;
  R ft, hit, z0;
};
struct Spr {
  R x, y, z, u, v, w, age, tau;
};
struct Bub {
  R x, y, z, r, age;
};
struct Lev {
  int nx, ny, nz;
  vector<R> ax, ay, az, dg, x, b, r;
  L id(int i, int j, int k) const { return ((L)i * ny + j) * nz + k; }
};
vector<Lev> mg;
// A p = b ; a* = positive coupling of cell to its +1 neighbour ; dg = diagonal (0 = not a water cell)
void coarsen() {
  while (true) {
    Lev& f = mg.back();
    if (min(f.nx, f.nz) <= 6) break;
    Lev c;
    c.nx = (f.nx + 1) / 2;
    c.ny = max(1, (f.ny % 2 == 0 || f.ny == 1) ? f.ny / 2 : f.ny);
    bool hy = (f.ny % 2 == 0);
    if (f.ny == 1) c.ny = 1;
    c.nz = (f.nz + 1) / 2;
    L n = (L)c.nx * c.ny * c.nz;
    c.ax.assign(n, 0);
    c.ay.assign(n, 0);
    c.az.assign(n, 0);
    c.dg.assign(n, 0);
    c.x.assign(n, 0);
    c.b.assign(n, 0);
    c.r.assign(n, 0);
    pfor(0, c.nx, [&](L ci) {
      for (int i = 2 * ci; i < min<L>(2 * ci + 2, f.nx); i++)
        for (int j = 0; j < f.ny; j++)
          for (int k = 0; k < f.nz; k++) {
            L q = f.id(i, j, k);
            if (f.dg[q] == 0) continue;
            int cj = hy ? j / 2 : j, ck = k / 2;
            L C = c.id(ci, cj, ck);
            c.dg[C] += f.dg[q];
            if (i + 1 < f.nx) {
              if (i & 1) c.ax[C] += f.ax[q];
              else c.dg[C] -= 2 * f.ax[q];
            }
            if (k + 1 < f.nz) {
              if (k & 1) c.az[C] += f.az[q];
              else c.dg[C] -= 2 * f.az[q];
            }
            if (f.ny > 1) {
              if (!hy) c.ay[C] += f.ay[q];
              else if (c.ny == 1 || !(j & 1)) c.dg[C] -= 2 * f.ay[q];
              else c.ay[C] += f.ay[q];
            }
          }
    });
    pfor(0, n / 4096 + 1, [&](L b) {
      for (L q = b * 4096; q < min(n, (b + 1) * 4096); q++)
        if (c.dg[q] < 1e-6f) c.dg[q] = 0;
    });
    mg.push_back(std::move(c));
    if (mg.size() > 9) break;
  }
}
inline R nb(const Lev& m, const vector<R>& x, int i, int j, int k, L q) {
  R s = 0;
  if (i + 1 < m.nx) s += m.ax[q] * x[q + (L)m.ny * m.nz];
  if (i > 0) {
    L o = q - (L)m.ny * m.nz;
    s += m.ax[o] * x[o];
  }
  if (k + 1 < m.nz) s += m.az[q] * x[q + 1];
  if (k > 0) s += m.az[q - 1] * x[q - 1];
  if (m.ny > 1) {
    L a = m.id(i, j + 1 < m.ny ? j + 1 : 0, k), b = m.id(i, j ? j - 1 : m.ny - 1, k);
    s += m.ay[q] * x[a] + m.ay[b] * x[b];
  }
  return s;
}
void smooth(Lev& m, int col) {
  pfor(0, m.nx, [&](L i) {
    for (int j = 0; j < m.ny; j++)
      for (int k = (int)((i + j + col) & 1); k < m.nz; k += 2) {
        L q = m.id(i, j, k);
        if (m.dg[q] > 0) m.x[q] = (m.b[q] + nb(m, m.x, i, j, k, q)) / m.dg[q];
      }
  });
}
void vcyc(int l) {
  Lev& m = mg[l];
  pfor(0, m.nx, [&](L i) { memset(&m.x[m.id(i, 0, 0)], 0, sizeof(R) * m.ny * m.nz); });
  if (l + 1 == (int)mg.size()) {
    for (int s = 0; s < 20; s++) {
      smooth(m, 0);
      smooth(m, 1);
    }
    for (int s = 0; s < 20; s++) {
      smooth(m, 1);
      smooth(m, 0);
    }
    return;
  }
  for (int s = 0; s < 2; s++) {
    smooth(m, 0);
    smooth(m, 1);
  }
  Lev& c = mg[l + 1];
  bool hy = (m.ny % 2 == 0);
  pfor(0, c.nx, [&](L ci) {
    for (L q = c.id(ci, 0, 0); q < c.id(ci, 0, 0) + (L)c.ny * c.nz; q++) c.b[q] = 0;
    for (int i = 2 * ci; i < min<L>(2 * ci + 2, m.nx); i++)
      for (int j = 0; j < m.ny; j++)
        for (int k = 0; k < m.nz; k++) {
          L q = m.id(i, j, k);
          if (m.dg[q] > 0) c.b[c.id(ci, hy ? j / 2 : j, k / 2)] += m.b[q] - (m.dg[q] * m.x[q] - nb(m, m.x, i, j, k, q));
        }
  });
  vcyc(l + 1);
  pfor(0, m.nx, [&](L i) {
    for (int j = 0; j < m.ny; j++)
      for (int k = 0; k < m.nz; k++) {
        L q = m.id(i, j, k);
        if (m.dg[q] > 0) m.x[q] += 1.6f * c.x[c.id(i / 2, hy ? j / 2 : j, k / 2)];
      }
  });
  for (int s = 0; s < 2; s++) {
    smooth(m, 1);
    smooth(m, 0);
  }
}
double dot(const vector<R>& a, const vector<R>& b) {
  vector<double> s(nx);
  double* S = s.data();
  pfor(0, nx, [&](L i) {
    double t = 0;
    for (L q = id(i, 0, 0); q < id(i, 0, 0) + (L)ny * nz; q++) t += (double)a[q] * b[q];
    S[i] = t;
  });
  double t = 0;
  for (double v : s) t += v;
  return t;
}
int pcg(vector<R>& p, vector<R>& rhs) {
  Lev& m = mg[0];
  static vector<R> r, z, d, Ad;
  r.resize(N);
  d.resize(N);
  Ad.resize(N);
  auto mul = [&](vector<R>& x, vector<R>& y) {
    pfor(0, nx, [&](L i) {
      for (int j = 0; j < ny; j++)
        for (int k = 0; k < nz; k++) {
          L q = id(i, j, k);
          y[q] = m.dg[q] > 0 ? m.dg[q] * x[q] - nb(m, x, i, j, k, q) : 0;
        }
    });
  };
  mul(p, Ad);
  pfor(0, nx, [&](L i) {
    for (L q = id(i, 0, 0); q < id(i, 0, 0) + (L)ny * nz; q++) {
      r[q] = m.dg[q] > 0 ? rhs[q] - Ad[q] : 0;
      if (m.dg[q] <= 0) p[q] = 0;
    }
  });
  double r0 = sqrt(dot(rhs, rhs)) + 1e-20, rz = 0;
  int it = 0;
  for (; it < 60; it++) {
    if (sqrt(dot(r, r)) < 2e-4 * r0) break;
    m.b = r;
    vcyc(0);
    double n = dot(r, m.x);
    double be = it ? n / rz : 0;
    rz = n;
    pfor(0, nx, [&](L i) {
      for (L q = id(i, 0, 0); q < id(i, 0, 0) + (L)ny * nz; q++) d[q] = m.x[q] + be * d[q];
    });
    mul(d, Ad);
    double al = rz / (dot(d, Ad) + 1e-30);
    pfor(0, nx, [&](L i) {
      for (L q = id(i, 0, 0); q < id(i, 0, 0) + (L)ny * nz; q++) {
        p[q] += al * d[q];
        r[q] -= al * Ad[q];
      }
    });
  }
  return it;
}
vector<R> U[3], W[3], phi, phiO, pr, rhs, alpha;
vector<R> fr[3];
vector<char> val[3];
struct St {
  int i, j, k;
  R f, g, e;
};
static inline St st(R x, R y, R z, int a) {
  x /= h;
  y /= h;
  z /= h;
  if (a != 0) x -= .5f;
  if (a != 1) y -= .5f;
  if (a != 2) z -= .5f;
  St s;
  R fx = floorf(x), fy = floorf(y), fz = floorf(z);
  s.i = (int)fx;
  s.j = (int)fy;
  s.k = (int)fz;
  s.f = x - fx;
  s.g = y - fy;
  s.e = z - fz;
  if (s.i < 0) {
    s.i = 0;
    s.f = 0;
  }
  if (s.k < 0) {
    s.k = 0;
    s.e = 0;
  }
  if (s.i > nx - 2) {
    s.i = nx - 2;
    s.f = 1;
  }
  if (s.k > nz - 2) {
    s.k = nz - 2;
    s.e = 1;
  }
  return s;
}
R samp(const vector<R>& A, R x, R y, R z, int a) {
  St s = st(x, y, z, a);
  R t = 0;
  for (int o = 0; o < 8; o++) {
    int I = o & 1, J = o >> 1 & 1, K = o >> 2;
    t +=
        (I ? s.f : 1 - s.f) * (J ? s.g : 1 - s.g) * (K ? s.e : 1 - s.e) * A[id(s.i + I, wy(((s.j + J) % ny + ny) % ny), s.k + K)];
  }
  return t;
}
int main(int c, char** v) {
  if (c < 2) {
    printf("breaker OUTDIR key=value ...\n");
    for (auto& e : P) printf("  %s=%g\n", e.first.c_str(), e.second);
    return 1;
  }
  string out = v[1];
  for (int i = 2; i < c; i++) {
    string s = v[i];
    auto e = s.find('=');
    if (s.substr(0, e) == "load") {
      loadf = s.substr(e + 1);
      continue;
    }
    if (!P.count(s.substr(0, e))) {
      printf("unknown %s\n", s.c_str());
      return 1;
    }
    P[s.substr(0, e)] = atof(s.c_str() + e + 1);
  }
  {
    FILE* f = fopen((out + "/params.txt").c_str(), "w");
    if (!f) {
      printf("no output folder\n");
      return 1;
    }
    for (auto& e : P) fprintf(f, "%s %g\n", e.first.c_str(), e.second);
    fclose(f);
  }
  h = P["dx"];
  nx = lround(P["Lx"] / h);
  ny = max(2L, lround(P["Ly"] / h));
  nz = lround(P["Lz"] / h);
  N = (L)nx * ny * nz;
  R g = P["g"], d = P["d"], H = P["H"], x0 = P["x0"];
  R Ly = ny * h, Lx = nx * h, Lz = nz * h;
  for (int a = 0; a < 3; a++) {
    U[a].assign(N, 0);
    W[a].assign(N, 0);
    fr[a].assign(N, 1);
    val[a].assign(N, 0);
  }
  phi.assign(N, 1);
  phiO = pr = rhs = alpha = phi;
  fill(pr.begin(), pr.end(), 0);
  fill(alpha.begin(), alpha.end(), 0);
  vector<R> bz(2 * nx + 2);
  for (int i = 0; i < 2 * nx + 2; i++) bz[i] = bed(i * h / 2 + P["ox"]) - P["oz"];
  auto B = [&](R x) {
    R t = clampf(x / h * 2, 0, 2 * nx);
    int i = (int)t;
    return bz[i] + (t - i) * (bz[i + 1] - bz[i]);
  };
  // open fraction of each face
  for (int i = 0; i < nx; i++)
    for (int j = 0; j < ny; j++)
      for (int k = 0; k < nz; k++) {
        L q = id(i, j, k);
        fr[0][q] = i == 0 ? 0 : clampf((k + 1) - bz[2 * i] / h, 0, 1);
        fr[1][q] = clampf((k + 1) - bz[2 * i + 1] / h, 0, 1);
        fr[2][q] = k == 0 ? 0 : clampf((k * h - bz[2 * i + 1]) / h + .5f, 0, 1);
      }
  R kk = sqrtf(3 * H / (4 * d * d * d)), cs = sqrtf(g * (d + H));
  auto eta = [&](R x) {
    R s = 1 / coshf(clampf(kk * (x - x0), -30, 30)), q = 1 / coshf(clampf((R)P["kt"] * (x - x0 - (R)P["S"]), -30, 30));
    return H * s * s - (R)P["A"] * q * q;
  };  // solitary wave minus a dip S metres ahead of the crest
  vector<Pt> p;
  uint32_t sd = hsh((int)P["seed"] + 77);
  R nA = P["noise"];
  // small crest-wise unevenness seeds the 3D breakup
  R ph[24];
  for (R& a : ph) a = rnd(sd) * 6.283f;
  auto nz3 = [&](R x, R y, int o) {
    R s = 0;
    for (int m = 1; m <= 8; m++) s += sinf(6.2832f * m * y / Ly + ph[(m * 3 + o) % 24] + x * (0.7f * m / Ly)) / sqrtf(m);
    return s * nA;
  };
  if (loadf.empty())
    for (int i = 0; i < nx; i++)
      for (int j = 0; j < ny; j++)
        for (int k = 0; k < nz; k++)
          for (int o = 0; o < 8; o++) {
            Pt q;
            memset(&q, 0, sizeof q);
            q.x = (i + ((o & 1) + rnd(sd)) * .5f) * h;
            q.y = (j + ((o >> 1 & 1) + rnd(sd)) * .5f) * h;
            q.z = (k + ((o >> 2) + rnd(sd)) * .5f) * h;
            R e = eta(q.x);
            if (q.z < B(q.x) || q.z > d + e) continue;
            R de = (eta(q.x + .05f) - eta(q.x - .05f)) * 10;
            R r = e / (d + e);
            q.u = cs * r;
            q.w = -cs * d * de / ((d + e) * (d + e)) * q.z;
            R am = max((R)0, e / H);
            if (P["flow"] > 0 && rnd(sd) < P["flow"]) q.tag = (int)p.size() + 1;
            q.u += am * nz3(q.x, q.y, 0);
            q.v = am * nz3(q.x, q.y, 1);
            p.push_back(q);
          }
  double t = 0;
  vector<Bub> bu;
  if (!loadf.empty()) {  // restart from a narrow run: crop, repeat along the crest, add crest-wise unevenness
    FILE* f = fopen(loadf.c_str(), "rb");
    if (!f) {
      printf("no dump\n");
      return 1;
    }
    L n[2];
    float hh[5];
    fread(n, 8, 2, f);
    fread(hh, 4, 5, f);
    vector<Pt> s(n[0]);
    vector<Bub> sb(n[1]);
    {
      L at = ftell(f);
      fseek(f, 0, SEEK_END);
      bool ok = ftell(f) - at == (L)(n[0] * sizeof(Pt) + n[1] * sizeof(Bub));
      fseek(f, at, SEEK_SET);
      if (!ok) {
        printf("dump is from another version of this program\n");
        return 1;
      }
    }
    fread(s.data(), sizeof(Pt), n[0], f);
    fread(sb.data(), sizeof(Bub), n[1], f);
    fclose(f);
    if (fabsf(hh[0] - h) > 1e-5f) {
      printf("dump has another cell size %g\n", hh[0]);
      return 1;
    }
    t = hh[1];
    float sLy = hh[2], DX = hh[3] - P["ox"], DZ = hh[4] - P["oz"];
    int rep = lround(Ly / sLy);
    R sv = P["seedv"];
    // unevenness of a real lip: random swirls between seedlo and seedhi metres wide along the crest, plus a weaker long part. seedv = rms speed
    struct Md {
      R ky, kx, kz, p, a;
    };
    vector<Md> md[3];
    for (int o = 0; o < 3; o++) {
      R e = 0;
      for (int m = 1; m <= 64; m++) {
        R lam = Ly / m;
        if (lam < P["seedlo"]) break;
        Md q;
        q.ky = 6.2832f * m / Ly;
        q.kx = q.ky * (rnd(sd) - .5f) * 1.6f;
        q.kz = q.ky * (rnd(sd) - .5f) * 1.6f;
        q.p = 6.2832f * rnd(sd);
        q.a = (lam > P["seedhi"] ? .5f : 1.f) * (.5f + rnd(sd));
        e += q.a * q.a * .5f;
        md[o].push_back(q);
      }
      for (auto& q : md[o]) q.a /= sqrtf(e + 1e-9f);
    }
    auto wob = [&](R x, R y, R z, int o) {
      R a = 0;
      for (auto& q : md[o]) a += q.a * sinf(q.ky * y + q.kx * x + q.kz * z + q.p);
      return a * sv;
    };
    for (int m = 0; m < rep; m++)
      for (auto q : s) {
        q.x += DX;
        q.z += DZ;
        if (q.x < 0 || q.x >= Lx || q.z < 0 || q.z >= Lz) continue;
        q.y += m * sLy;
        memset(q.s, 0, sizeof q.s);
        q.ft = q.hit = 0;
        if (rep > 1) {
          q.x += .25f * h * (rnd(sd) - .5f);
          q.y += .6f * h * (rnd(sd) - .5f);
          q.z += .25f * h * (rnd(sd) - .5f);
          q.y -= floorf(q.y / Ly) * Ly;
          if (q.y >= Ly) q.y = 0;
          q.x = clampf(q.x, .01f * h, Lx - .01f * h);
          R sp = min(1.f, sqrtf(q.u * q.u + q.w * q.w) / 6.f);
          q.u += sp * wob(q.x, q.y, q.z, 0);
          q.v += sp * wob(q.x, q.y, q.z, 1);
          q.w += sp * wob(q.x, q.y, q.z, 2);
        }
        p.push_back(q);
      }
    for (int m = 0; m < rep; m++)
      for (auto b : sb) {
        b.x += DX;
        b.z += DZ;
        b.y += m * sLy;
        if (b.x < 0 || b.x >= Lx || b.z < 0 || b.z >= Lz || b.y >= Ly) continue;
        bu.push_back(b);
      }
    printf("restart at t=%.3f, %d copies\n", t, rep);
  }
  printf("grid %d %d %d = %.2fM cells, %.2fM particles, c=%.2f\n", nx, ny, nz, N / 1e6, p.size() / 1e6, cs);
  fflush(stdout);
  vector<Spr> sp;
  const R hitg = P["hitg"], tfly = P["tfly"], keep = P["keep"], jit = P["jit"], tbr = P["tbr"], shed = P["shed"];
  vector<R> near(N, -9);
  const int nr = max(2, (int)lroundf(.3f / h));
  const bool brk = P["spray"] > 0;
  double tL = -1, xL = 0;
  vector<R> carry(N, 0);
  int fno = 0, steps = 0;
  double entr = 0;
  auto T0 = chrono::steady_clock::now();
  vector<L> cs0;
  vector<Pt> p2;
  auto buildPhi = [&]() {  // sort + distance to particles
    vector<L>& s = cs0;
    s.assign(N + 1, 0);
    vector<int> cell(p.size());
    int* ce = cell.data();
    pfor(0, (L)p.size() / 65536 + 1, [&](L b) {
      for (L a = b * 65536; a < min<L>(p.size(), (b + 1) * 65536); a++)
        ce[a] =
            (int)id((int)clampf(p[a].x / h, 0, nx - 1), (int)clampf(p[a].y / h, 0, ny - 1), (int)clampf(p[a].z / h, 0, nz - 1));
    });
    for (size_t a = 0; a < p.size(); a++) s[ce[a] + 1]++;
    for (L q = 0; q < N; q++) s[q + 1] += s[q];
    p2.resize(p.size());
    vector<L> pos(s.begin(), s.end() - 1);
    for (size_t a = 0; a < p.size(); a++) p2[pos[ce[a]]++] = p[a];
    p.swap(p2);
    phiO.swap(phi);
    R rr = .62f * h;
    pfor(0, nx, [&](L i) {
      for (int j = 0; j < ny; j++)
        for (int k = 0; k < nz; k++) {
          R X = (i + .5f) * h, Y = (j + .5f) * h, Z = (k + .5f) * h;
          R bd = 9e9f;
          int cnt = 0;
          for (int a = max<L>(0, i - 1); a <= min<L>(nx - 1, i + 1); a++)
            for (int bb = j - 1; bb <= j + 1; bb++) {
              L q0 = id(a, wy(bb), max(0, k - 1)), q1 = id(a, wy(bb), min(nz - 1, k + 1));
              for (L n = s[q0]; n < s[q1 + 1]; n++) {
                R dy = fabsf(p[n].y - Y);
                if (dy > Ly * .5f) dy = Ly - dy;
                R D = (p[n].x - X) * (p[n].x - X) + dy * dy + (p[n].z - Z) * (p[n].z - Z);
                if (D < bd) bd = D;
                cnt++;
              }
            }
          R f = bd < 8e9f ? sqrtf(bd) - rr : 1.5f * h;
          if (cnt >= 150 && f > -.3f * h) f = -.3f * h;
          if (Z < bz[2 * i + 1] && k < nz - 1) f = min(f, (R)1.5f * h);
          phi[id(i, j, k)] = f;
        }
      for (int j = 0; j < ny; j++)
        for (int k = nz - 2; k >= 0; k--) {
          L q = id(i, j, k);
          if ((k + .5f) * h < bz[2 * i + 1] + 2.5f * h && phi[q] >= 0 && phi[q + 1] < 0) phi[q] = -.3f * h;
        }
    });
  };
  buildPhi();
  phiO = phi;
  auto save = [&]() {
    char fn[512];
    snprintf(fn, 512, "%s/f%04d.bin", out.c_str(), fno);
    FILE* f = fopen(fn, "wb");
    // density field for meshing: smoothed particle coverage
    vector<Half> o(N), al(N);
    pfor(0, nx, [&](L i) {
      for (int j = 0; j < ny; j++)
        for (int k = 0; k < nz; k++) {
          R s = 0, w = 0;
          for (int a = -1; a <= 1; a++)
            for (int b = -1; b <= 1; b++)
              for (int e = -1; e <= 1; e++) {
                int I = i + a, K = k + e;
                if (I < 0 || I >= nx || K < 0 || K >= nz) continue;
                R ww = (a ? 1 : 2) * (b ? 1 : 2) * (e ? 1 : 2);
                s += ww * phi[id(I, wy(j + b), K)];
                w += ww;
              }
          o[id(i, j, k)] = s / w / h;
          al[id(i, j, k)] = alpha[id(i, j, k)];
        }
    });
    int hd[5] = {nx, ny, nz, (int)bu.size(), (int)sp.size()};
    float hf[3] = {h, (float)t, 0};
    fwrite(hd, 4, 5, f);
    fwrite(hf, 4, 3, f);
    fwrite(o.data(), 2, N, f);
    fwrite(al.data(), 2, N, f);
    fwrite(bu.data(), sizeof(Bub), bu.size(), f);
    {
      vector<Half> bv(3 * bu.size());
      pfor(0, 64, [&](L b) {
        for (L n = b * (L)bu.size() / 64; n < (b + 1) * (L)bu.size() / 64; n++)
          for (int a = 0; a < 3; a++) bv[3 * n + a] = samp(U[a], bu[n].x, bu[n].y, bu[n].z, a);
      });
      fwrite(bv.data(), 2, bv.size(), f);
    }
    fwrite(sp.data(), sizeof(Spr), sp.size(), f);
    fclose(f);
    if (P["flow"] > 0) {  // tagged water and the middle velocity slice, for studying the flow
      snprintf(fn, 512, "%s/w%04d.flow", out.c_str(), fno);
      f = fopen(fn, "wb");
      vector<R> tg;
      for (auto& q : p)
        if (q.tag) tg.insert(tg.end(), {(R)q.tag, q.x, q.z, q.u, q.w});
      int n = tg.size() / 5;
      vector<R> sl(2 * (size_t)nx * nz);
      for (int i = 0; i < nx; i++)
        for (int k = 0; k < nz; k++) {
          sl[(size_t)i * nz + k] = samp(U[0], (i + .5f) * h, Ly * .5f, (k + .5f) * h, 0);
          sl[(size_t)(nx + i) * nz + k] = samp(U[2], (i + .5f) * h, Ly * .5f, (k + .5f) * h, 2);
        }
      fwrite(&n, 4, 1, f);
      fwrite(tg.data(), 4, tg.size(), f);
      fwrite(sl.data(), 4, sl.size(), f);
      fclose(f);
    }
    if (P["vel"] > 0) {
      vector<Half> V(3 * N);
      pfor(0, nx, [&](L i) {
        for (int j = 0; j < ny; j++)
          for (int k = 0; k < nz; k++) {
            L q = id(i, j, k);
            V[3 * q] = .5f * (U[0][q] + (i + 1 < nx ? U[0][q + (L)ny * nz] : 0));
            V[3 * q + 1] = .5f * (U[1][q] + U[1][id(i, wy(j + 1), k)]);
            V[3 * q + 2] = .5f * (U[2][q] + (k + 1 < nz ? U[2][q + 1] : 0));
          }
      });
      snprintf(fn, 512, "%s/v%04d.bin", out.c_str(), fno);
      f = fopen(fn, "wb");
      fwrite(hd, 4, 5, f);
      fwrite(hf, 4, 3, f);
      fwrite(V.data(), 2, 3 * N, f);
      fclose(f);
    }
    if (P["path"] >
        0) {  // mean travel of the water in each cell, spread two cells into the air: where every bit of the surface came from
      vector<R> M[3], C(N, 0);
      for (auto& m : M) m.assign(N, 0);
      pfor(0, nx, [&](L i) {
        for (int j = 0; j < ny; j++)
          for (int k = 0; k < nz; k++) {
            L q = id(i, j, k);
            for (L n = cs0[q]; n < cs0[q + 1]; n++)
              for (int a = 0; a < 3; a++) M[a][q] += p[n].s[a];
            C[q] = cs0[q + 1] - cs0[q];
            if (C[q] > 0) {
              for (int a = 0; a < 3; a++) M[a][q] /= C[q];
              C[q] = 1;
            }
          }
      });
      for (int it = 0; it < 3; it++) {
        vector<R> K = C;
        pfor(1, nx - 1, [&](L i) {
          for (int j = 0; j < ny; j++)
            for (int k = 1; k < nz - 1; k++) {
              L q = id(i, j, k);
              if (C[q] > 0) continue;
              R s[3] = {0, 0, 0};
              int n = 0;
              for (L o : {q - (L)ny * nz, q + (L)ny * nz, id(i, wy(j - 1), k), id(i, wy(j + 1), k), q - 1, q + 1})
                if (C[o] > 0) {
                  n++;
                  for (int a = 0; a < 3; a++) s[a] += M[a][o];
                }
              if (n) {
                for (int a = 0; a < 3; a++) M[a][q] = s[a] / n;
                K[q] = 1;
              }
            }
        });
        C.swap(K);
      }
      vector<Half> o3(3 * N);
      pfor(0, nx, [&](L i) {
        for (L q = id(i, 0, 0); q < id(i, 0, 0) + (L)ny * nz; q++)
          for (int a = 0; a < 3; a++) o3[3 * q + a] = M[a][q];
      });
      snprintf(fn, 512, "%s/m%04d.bin", out.c_str(), fno);
      f = fopen(fn, "wb");
      fwrite(o3.data(), 2, 3 * N, f);
      fclose(f);
    }
    printf("f%03d t=%.2f steps=%d bubbles=%.2fM air=%.2f m3/m spray=%.2f m3/m wall=%.0fs\n", fno, t, steps, bu.size() / 1e6,
           entr / Ly, sp.size() * h * h * h / 8 / Ly, chrono::duration<double>(chrono::steady_clock::now() - T0).count());
    fflush(stdout);
    fno++;
  };
  save();
  double tn = t + 1 / P["fps"];
  bool dumped = false;
  const bool vr = P["rho"] > 0;
  const int entry = P["entry"];
  const R P_top = P["d"] - P["oz"] + .6f;
  const R z_sp =
      P["d"] - P["oz"] + 1.f;  // z_sp: splash takes off below this. P_top: no landing above this, so the tube's roof stays clear
  const bool cut = !loadf.empty();  // cut-out tank: ignore air near its back wall

  while (t < P["T"]) {  // time step
    const R AM = P["amax"];
    vector<R> vm(64, 0);
    R* VM = vm.data();
    pfor(0, 64, [&](L b) {
      R m = 0;
      for (L a = b * p.size() / 64; a < (L)((b + 1) * p.size() / 64); a++)
        m = max(m, p[a].u * p[a].u + p[a].v * p[a].v + p[a].w * p[a].w);
      VM[b] = m;
    });
    R mx = sqrtf(*max_element(vm.begin(), vm.end()));
    R dt = min<R>(P["cfl"] * h / (mx + .1f), .02f);
    bool sv = false;
    if (t + dt >= tn) {
      dt = max(1e-4, tn - t);
      sv = true;
    }
    // particles to grid, slabs of 4 cells, even then odd
    for (int a = 0; a < 3; a++) {
      pfor(0, nx, [&](L i) {
        memset(&U[a][id(i, 0, 0)], 0, sizeof(R) * ny * nz);
        memset(&W[a][id(i, 0, 0)], 0, sizeof(R) * ny * nz);
      });
    }
    int ns = (nx + 3) / 4;
    for (int col = 0; col < 2; col++)
      pfor(0, (ns + 1 - col) / 2, [&](L sl) {
        int i0 = (2 * sl + col) * 4, i1 = min(nx, i0 + 4);
        for (L n = cs0[id(i0, 0, 0)]; n < cs0[i1 >= nx ? N : id(i1, 0, 0)]; n++) {
          Pt& q = p[n];
          R vv[3] = {q.u, q.v, q.w};
          for (int a = 0; a < 3; a++) {
            St s = st(q.x, q.y, q.z, a);
            for (int o = 0; o < 8; o++) {
              int I = o & 1, J = o >> 1 & 1, K = o >> 2;
              R w = (I ? s.f : 1 - s.f) * (J ? s.g : 1 - s.g) * (K ? s.e : 1 - s.e);
              L z = id(s.i + I, ((s.j + J) % ny + ny) % ny, s.k + K);
              U[a][z] += w * (vv[a] + h * (q.c[a * 3] * (I - s.f) + q.c[a * 3 + 1] * (J - s.g) + q.c[a * 3 + 2] * (K - s.e)));
              W[a][z] += w;
            }
          }
        }
      });
    pfor(0, nx, [&](L i) {
      for (int j = 0; j < ny; j++)
        for (int k = 0; k < nz; k++) {
          L q = id(i, j, k);
          for (int a = 0; a < 3; a++) {
            bool ok = W[a][q] > 1e-5f;
            U[a][q] = ok ? U[a][q] / W[a][q] : 0;
            val[a][q] = ok;
          }
          if (val[2][q]) {
            R al = k ? .5f * (alpha[q] + alpha[q - 1]) : 0;
            U[2][q] -= dt * g * (vr ? 1 : 1 - min(al, .6f));
          }
        }
    });
    // pressure
    mg.clear();
    {
      Lev m;
      m.nx = nx;
      m.ny = ny;
      m.nz = nz;
      m.ax.assign(N, 0);
      m.ay = m.az = m.dg = m.x = m.b = m.ax;
      mg.push_back(std::move(m));
    }
    Lev& m = mg[0];
    auto be = [&](L a, L b) { return vr ? 1 / (1 - min(.6f, .5f * (alpha[a] + alpha[b]))) : 1.f; };
    auto th = [&](R a, R b) { return 1.f / clampf(a / (a - b), .05f, 1); };
    pfor(0, nx, [&](L i) {
      for (int j = 0; j < ny; j++)
        for (int k = 0; k < nz; k++) {
          L q = id(i, j, k);
          if (phi[q] >= 0) {
            rhs[q] = 0;
            continue;
          }
          R D = 0, dv = 0;
          auto side = [&](R f, bool in, L o, R* c) {
            if (f <= 0) return;
            if (!in) {
              D += f;
              return;
            }
            f *= be(q, o);
            if (phi[o] < 0) {
              D += f;
              if (c) *c = f;
            } else D += f * th(phi[q], phi[o]);
          };
          L xp = q + (L)ny * nz, xm = q - (L)ny * nz, yp = id(i, wy(j + 1), k), ym = id(i, wy(j - 1), k);
          if (i + 1 < nx) {
            side(fr[0][xp], true, xp, &m.ax[q]);
            dv += fr[0][xp] * U[0][xp];
          }
          if (i > 0) {
            side(fr[0][q], true, xm, 0);
            dv -= fr[0][q] * U[0][q];
          }
          side(fr[1][yp], true, yp, &m.ay[q]);
          side(fr[1][q], true, ym, 0);
          dv += fr[1][yp] * U[1][yp] - fr[1][q] * U[1][q];
          if (k + 1 < nz) {
            side(fr[2][q + 1], true, q + 1, &m.az[q]);
            dv += fr[2][q + 1] * U[2][q + 1];
          } else D += 1;
          if (k > 0) {
            side(fr[2][q], true, q - 1, 0);
            dv -= fr[2][q] * U[2][q];
          }
          // keep the particle count honest: gently push crowded cells apart
          int cn = (int)(cs0[q + 1] - cs0[q]);
          R ex = cn > 12 ? min((cn - 12) * .02f, .3f) * h / dt * .25f : 0;
          if (entry && alpha[q] > AM) ex += min((alpha[q] - AM) * .5f, .4f) * h / dt * .25f;
          m.dg[q] = D > 1e-4f ? D : 0;
          rhs[q] = D > 1e-4f ? -dv + ex : 0;
        }
    });
    coarsen();
    int it = pcg(pr, rhs);
    pfor(0, nx, [&](L i) {
      for (int j = 0; j < ny; j++)
        for (int k = 0; k < nz; k++) {
          L q = id(i, j, k);
          L o[3] = {i ? q - (L)ny * nz : -1, id(i, wy(j - 1), k), k ? q - 1 : -1};
          for (int a = 0; a < 3; a++) {
            if (fr[a][q] <= 0 || o[a] < 0) {
              U[a][q] = 0;
              val[a][q] = 1;
              continue;
            }
            bool A = phi[o[a]] < 0, Bq = phi[q] < 0;
            if (!A && !Bq) {
              val[a][q] = 0;
              continue;
            }
            R gp = A && Bq ? pr[q] - pr[o[a]] : Bq ? pr[q] * th(phi[q], phi[o[a]]) : -pr[o[a]] * th(phi[o[a]], phi[q]);
            U[a][q] -= gp * be(q, o[a]);
            val[a][q] = 1;
          }
        }
    });
    // extend velocity into the air
    for (int a = 0; a < 3; a++)
      for (int s = 0; s < 4; s++) {
        static vector<char> nv;
        nv = val[a];
        pfor(0, nx, [&](L i) {
          for (int j = 0; j < ny; j++)
            for (int k = 0; k < nz; k++) {
              L q = id(i, j, k);
              if (val[a][q]) continue;
              R S = 0;
              int n = 0;
              auto ad = [&](L o) {
                if (val[a][o] == 1) {
                  S += U[a][o];
                  n++;
                }
              };
              if (i) ad(q - (L)ny * nz);
              if (i + 1 < nx) ad(q + (L)ny * nz);
              ad(id(i, wy(j - 1), k));
              ad(id(i, wy(j + 1), k));
              if (k) ad(q - 1);
              if (k + 1 < nz) ad(q + 1);
              if (n) {
                U[a][q] = S / n;
                nv[q] = 2;
              }
            }
        });
        pfor(0, nx, [&](L i) {
          for (L q = id(i, 0, 0); q < id(i, 0, 0) + (L)ny * nz; q++)
            if (nv[q] == 2) nv[q] = 1;
        });
        val[a] = nv;
      }
    // grid to particles, move (midpoint). Lone droplets fly ballistically.
    pfor(0, 256, [&](L b) {
      for (L n = b * p.size() / 256; n < (L)((b + 1) * p.size() / 256); n++) {
        Pt& q = p[n];
        R* vv = &q.u;
        L ce = id((int)clampf(q.x / h, 0, nx - 1), (int)clampf(q.y / h, 0, ny - 1), (int)clampf(q.z / h, 0, nz - 1));
        bool lone = cs0[ce + 1] - cs0[ce] <= 1 && phi[ce] > -.25f * h;
        if (brk && t > .5 && q.x > 8 && q.x < Lx - 7) {
          R gp = 0;
          int I = (int)clampf(q.x / h, 0, nx - 1), J = (int)clampf(q.y / h, 0, ny - 1), K = (int)clampf(q.z / h, 1, nz - 2);
          if (!lone) {
            L m0 = id(I, J, K);
            R gx = (pr[m0 + (L)ny * nz * (I + 1 < nx)] - pr[m0 - (L)ny * nz * (I > 0)]) * .5f,
              gz = (pr[m0 + 1] - pr[m0 - 1]) * .5f;
            gp = sqrtf(gx * gx + gz * gz) / (dt * g);
          }
          // (never near the end walls, where slapping water looks the same) it has landed when it was falling free and suddenly feels a hard push near sea level while coming down fast (crowding inside the thin lip also pushes, higher up); that marks the water around it too
          if (q.ft > tfly && gp > hitg && q.z < P_top && q.w < -2.5f) {
            q.ft = 0;
            q.hit = t;
            for (int a = max(0, I - nr); a <= min(nx - 1, I + nr); a++)
              for (int b = -min(nr, ny / 2); b <= min(nr, (ny - 1) / 2); b++)
                for (int e = max(0, K - nr); e <= min(nz - 1, K + nr); e++) near[id(a, ((J + b) % ny + ny) % ny, e)] = t;
          }
          bool air = gp < .3f;
          if (air && q.ft <= 0) q.z0 = q.z;
          q.ft = air ? q.ft + dt : max((R)0, q.ft - 2 * dt);
          if (!air && q.ft < .03f && t - near[ce] < .06f) q.hit = t;
        }
        if (lone) {
          q.w -= dt * g;
          memset(q.c, 0, sizeof q.c);
        } else
          for (int a = 0; a < 3; a++) {
            St s = st(q.x, q.y, q.z, a);
            R V = 0, G[3] = {0, 0, 0};
            for (int o = 0; o < 8; o++) {
              int I = o & 1, J = o >> 1 & 1, K = o >> 2;
              R wx = I ? s.f : 1 - s.f, wY = J ? s.g : 1 - s.g, wz = K ? s.e : 1 - s.e;
              R u = U[a][id(s.i + I, ((s.j + J) % ny + ny) % ny, s.k + K)];
              V += wx * wY * wz * u;
              G[0] += (I ? 1 : -1) * wY * wz * u;
              G[1] += (J ? 1 : -1) * wx * wz * u;
              G[2] += (K ? 1 : -1) * wx * wY * u;
            }
            vv[a] = V;
            for (int e = 0; e < 3; e++) q.c[a * 3 + e] = G[e] / h;
          }
        R X = q.x + .5f * dt * q.u, Y = q.y + .5f * dt * q.v, Z = q.z + .5f * dt * q.w;
        R u = q.u, v1 = q.v, w = q.w;
        if (!lone) {
          u = samp(U[0], X, Y, Z, 0);
          v1 = samp(U[1], X, Y, Z, 1);
          w = samp(U[2], X, Y, Z, 2);
        }
        q.x += dt * u;
        q.y += dt * v1;
        q.z += dt * w;
        q.s[0] += dt * u;
        q.s[1] += dt * v1;
        q.s[2] += dt * w;
        q.y -= floorf(q.y / Ly) * Ly;
        if (q.y >= Ly) q.y = 0;
        q.x = clampf(q.x, .01f * h, Lx - .01f * h);
        q.z = clampf(q.z, .01f * h, Lz - .01f * h);
        R bb = B(q.x);
        if (q.z < bb + .02f * h) {
          q.z = bb + .02f * h;
          if (q.w < 0) q.w = 0;
        }
      }
    });
    // after the landing, water that takes off from near sea level is splash and breaks up; the lip took off from the crest, so it stays whole
    // water that has been through the impact cannot hold together as a sheet: once airborne it breaks into spray, and it rejoins the sea as white water
    if (brk && tL < 0) {
      double sx = 0;
      L n = 0;
      vector<int> c(ny, 0);
      for (auto& q : p)
        if (q.hit > 0 && t - q.hit < .15f) {
          sx += q.x;
          n++;
          c[min(ny - 1, max(0, (int)(q.y / h)))]++;
        }
      int w = 0;
      for (int v : c) w += v > 10;
      // landed only when most of the crest has touched down: one drip falling early is not a landing
      if (w > .6f * ny && n > 40 * ny) {
        tL = t;
        xL = sx / n;
        printf("lip lands at t=%.2f x=%.2f\n", t, xL + P["ox"]);
      }
    }
    if (brk) {
      uint32_t s = hsh(steps * 31 + 7);
      size_t m = 0;
      auto ga = [&]() { return rnd(s) + rnd(s) + rnd(s) - 1.5f; };
      for (size_t n = 0; n < p.size(); n++) {
        Pt& q = p[n];
        bool go = tL > 0 && q.ft > .03f && q.z0 < z_sp && rnd(s) < dt / tbr;
        if (!go) go = q.hit > 0 && t - q.hit < keep && q.ft > .03f && rnd(s) < dt / tbr;
        if (!go && shed > 0 && q.ft > .25f && rnd(s) < dt * shed) go = samp(phi, q.x, q.y, q.z, 3) > -.45f * h;
        if (go) {
          R V = sqrtf(q.u * q.u + q.v * q.v + q.w * q.w);
          sp.push_back({q.x, q.y, q.z, q.u + jit * V * ga(), q.v + jit * V * ga(), q.w + jit * V * ga(), 0,
                        .35f * powf(rnd(s) + .02f, -.6f)});
        } else {
          if (m != n) p[m] = p[n];
          m++;
        }
      }
      p.resize(m);
      m = 0;
      for (size_t n = 0; n < sp.size(); n++) {
        Spr& q = sp[n];
        R k = 1 / (1 + dt / q.tau);
        q.u *= k;
        q.v *= k;
        q.w = (q.w - dt * g) * k;
        q.x = clampf(q.x + dt * q.u, .01f * h, Lx - .01f * h);
        q.y += dt * q.v;
        q.y -= floorf(q.y / Ly) * Ly;
        if (q.y >= Ly) q.y = 0;
        q.z = min(q.z + dt * q.w, Lz - .01f * h);
        q.age += dt;
        bool in = q.z <= B(q.x) + .05f * h;
        if (!in && q.age > .05f && q.w < 0) in = samp(phi, q.x, q.y, q.z, 3) < -.1f * h;
        if (in) {
          Pt a;
          memset(&a, 0, sizeof a);
          a.x = q.x;
          a.y = q.y;
          a.z = max(q.z, B(q.x) + .05f * h);
          a.u = q.u;
          a.v = q.v;
          a.w = q.w;
          a.e = min(1.f, q.age / (R)P["tfall"]);
          p.push_back(a);
        } else {
          if (m != n) sp[m] = q;
          m++;
        }
      }
      sp.resize(m);
    }
    buildPhi();
    if (entry == 2) {
      const R CJ = P["cj"], TF = P["tfall"], SUB = P["sub"], PV = P["pv"] * h * h * h;
      vector<vector<Bub>> rel(256);
      vector<double> av(256, 0);
      auto* RL = rel.data();
      double* AV = av.data();
      R i2 = h / (dt * g);
      pfor(0, 256, [&](L b) {
        uint32_t s = hsh(b * 131 + steps * 6151 + 3);
        for (L n = b * p.size() / 256; n < (L)((b + 1) * p.size() / 256); n++) {
          Pt& q = p[n];
          int I = (int)clampf(q.x / h, 1, nx - 2), J = min(ny - 1, (int)(q.y / h)), K = (int)clampf(q.z / h, 1, nz - 2);
          L o = id(I, J, K);
          if (q.z < B(q.x) + 2.5f * h || (cut && q.x < 8)) {
            q.e = 0;
            continue;
          }
          R head = pr[o] * i2;
          R gz = (pr[id(I, J, K - 1)] - pr[id(I, J, K + 1)]) * .5f * i2 / h,
            gx = (pr[o - (L)ny * nz] - pr[o + (L)ny * nz]) * .5f * i2 /
                 h;  // pressure head in metres, and its slope (1 = held up by the water below)
          if (phi[o] >= 0 || (head < SUB && gz * gz + gx * gx < .16f)) {
            q.e = min(1.f, q.e + dt / TF);
            continue;
          }
          if (head > SUB && gz > .6f) {
            if (rnd(s) > dt / .06f) continue;
            if (q.e > .4f && q.z < P_top) {
              R V = CJ * q.e * h * h * h * .125f;
              if (alpha[o] > AM) V = 0;
              AV[b] += V;
              R m = V / PV;
              int c = (int)m;
              if (rnd(s) < m - c) c++;
              for (int a = 0; a < c; a++) {
                Bub u;
                u.x = q.x + (rnd(s) - .5f) * .5f * h;
                u.y = clampf(q.y + (rnd(s) - .5f) * .5f * h, 0, Ly - 1e-4f);
                u.z = q.z + (rnd(s) - .5f) * .5f * h;
                u.r = min(.012f, .0008f * powf(rnd(s) + 1e-4f, -1 / 1.6f));
                u.age = 0;
                RL[b].push_back(u);
              }
            }
            q.e = 0;
          } else q.e = max(0.f, q.e - dt / 1.f);
        }
      });
      for (auto& x : rel) bu.insert(bu.end(), x.begin(), x.end());
      for (double x : av) entr += x;
    }
    // entrained air: (a) air closed off by water, (b) strong shear at the surface where the jet ploughs in
    if (t > .3) {
      vector<vector<Bub>> nb2(nx);
      auto* NB = nb2.data();
      vector<double> en(nx, 0);
      double* EN = en.data();
      R ks = P["kshear"], S0 = P["S0"], pv = P["pv"] * h * h * h, ke = P["ke"], l0 = P["l0"], U0 = P["U0"];
      pfor(1, nx - 1, [&](L i) {
        uint32_t s = hsh(i * 7919 + steps * 104729 + 1);
        for (int j = 0; j < ny; j++)
          for (int k = 1; k < nz - 1; k++) {
            L q = id(i, j, k);
            if (fabsf(phi[q]) > 1.2f * h) continue;
            L put = q;
            if ((k + .5f) * h < bz[2 * i + 1] + 2 * h) continue;
            R V = 0;
            if (phiO[q] > .1f * h && phi[q] <= 0 && (entry < 2 || pr[id(i, j, min(nz - 1, k + 1))] * h / (dt * g) > .1f)) {
              int n = 0;
              for (int a = -1; a <= 1; a++)
                for (int b = -1; b <= 1; b++)
                  for (int e = 1; e <= 2; e++) n += phi[id(i + a, wy(j + b), min(nz - 1, k + e))] < 0;
              if (n >= 9) V += h * h * h * .5f;
            }
            auto D = [&](int a, L A, L Bb) { return (U[a][A] - U[a][Bb]) / (2 * h); };
            L X1 = q + (L)ny * nz, X0 = q - (L)ny * nz, Y1 = id(i, wy(j + 1), k), Y0 = id(i, wy(j - 1), k);
            R s01 = D(0, Y1, Y0) + D(1, X1, X0), s02 = D(0, q + 1, q - 1) + D(2, X1, X0), s12 = D(1, q + 1, q - 1) + D(2, Y1, Y0),
              a0 = D(0, X1, X0), a1 = D(1, Y1, Y0), a2 = D(2, q + 1, q - 1);
            R S = sqrtf(2 * (a0 * a0 + a1 * a1 + a2 * a2) + s01 * s01 + s02 * s02 + s12 * s12);
            int wn = (phi[X1] < 0) + (phi[X0] < 0) + (phi[Y1] < 0) + (phi[Y0] < 0) + (phi[q + 1] < 0) + (phi[q - 1] < 0);
            if (!entry) {
              if (phi[q] < 0 && wn >= 4 && S > S0) V += ks * (S - S0) * dt * h * h * h;
            } else if (
                entry == 1 && phi[q] > -.3f * h &&
                S * h > U0) {  // the crease where falling water meets water: surface folded in on itself, fast closing or sliding
              int n = 0, al = 0;
              R lo = 9e9f;
              for (int a = -2; a <= 2; a++)
                for (int b = -1; b <= 1; b++)
                  for (int e = -2; e <= 2; e++) {
                    int I = i + a, K = k + e;
                    if (I < 0 || I >= nx || K < 0 || K >= nz) continue;
                    L o = id(I, wy(j + b), K);
                    al++;
                    if (phi[o] < 0) n++;
                    if (abs(a) <= 1 && abs(e) <= 1 && phi[o] < lo) {
                      lo = phi[o];
                      put = o;
                    }
                  }
              if (n > .62f * al && lo < -.4f * h) V += ke * (S * h - U0) * l0 * h * dt;
            }
            if (entry && alpha[put] > AM) V = 0;
            if (V <= 0) continue;
            EN[i] += V;
            carry[q] += V;
            while (carry[q] > pv * rnd(s) && carry[q] > 0) {
              carry[q] -= pv;
              Bub b;
              int pk = put % nz, pj = (put / nz) % ny, pi = put / ((L)ny * nz);
              b.x = (pi + rnd(s)) * h;
              b.y = (pj + rnd(s)) * h;
              b.z = (pk + rnd(s)) * h;
              b.r = min(.012f, .0008f * powf(rnd(s) + 1e-4f, -1 / 1.6f));
              b.age = 0;
              NB[i].push_back(b);
            }
          }
      });
      for (auto& x : nb2) bu.insert(bu.end(), x.begin(), x.end());
      for (double x : en) entr += x;
    }
    const R DS = P["disp"];
    pfor(0, 64, [&](L b) {
      uint32_t s = hsh(b + steps * 977);
      for (L n = b * bu.size() / 64; n < (L)((b + 1) * bu.size() / 64); n++) {
        Bub& q = bu[n];
        R wr = min(.28f, .22f * sqrtf(q.r / .002f));
        R u = samp(U[0], q.x, q.y, q.z, 0), v1 = samp(U[1], q.x, q.y, q.z, 1), w = samp(U[2], q.x, q.y, q.z, 2);
        R X = q.x + .5f * dt * u, Y = q.y + .5f * dt * v1, Z = q.z + .5f * dt * w;
        u = samp(U[0], X, Y, Z, 0);
        v1 = samp(U[1], X, Y, Z, 1);
        w = samp(U[2], X, Y, Z, 2);
        R jt = .05f * sqrtf(dt) * sqrtf(h);
        if (DS > 0) {
          int I = (int)clampf(q.x / h, 1, nx - 2), J = min(ny - 1, (int)(q.y / h)), K = (int)clampf(q.z / h, 1, nz - 2);
          L o = id(I, J, K);
          R a = 0;
          for (int c = 0; c < 3; c++) {
            R d0 = U[c][o + (L)ny * nz] - U[c][o - (L)ny * nz], d1 = U[c][id(I, wy(J + 1), K)] - U[c][id(I, wy(J - 1), K)],
              d2 = U[c][o + 1] - U[c][o - 1];
            a += d0 * d0 + d1 * d1 + d2 * d2;
          }
          R SS = sqrtf(a) / (2 * h);
          jt = DS * sqrtf(24 * (.15f * h) * (.15f * h) * SS * dt);
        }
        q.x += dt * u + jt * (rnd(s) - .5f);
        q.y += dt * v1 + jt * (rnd(s) - .5f);
        q.z += dt * (w + wr) + jt * (rnd(s) - .5f);
        q.y -= floorf(q.y / Ly) * Ly;
        if (q.y >= Ly) q.y = 0;
        q.x = clampf(q.x, 0, Lx - .01f * h);
        q.z = clampf(q.z, B(q.x), Lz - .01f * h);
        q.age += dt;
        R f = samp(phi, q.x, q.y + 0 * h, q.z, 3);
        if (f > .4f * h) q.r = -1;
        else if (f > -.3f * h && rnd(s) < dt * 1.5f) q.r = -1;
      }
    });
    bu.erase(remove_if(bu.begin(), bu.end(), [](const Bub& b) { return b.r < 0; }), bu.end());
    fill(alpha.begin(), alpha.end(), 0);
    R pv = P["pv"];
    for (auto& q : bu) { alpha[id((int)(q.x / h), min(ny - 1, (int)(q.y / h)), (int)(q.z / h))] += pv; }
    if (P["tdump"] >= 0 && !dumped && t + dt >= P["tdump"]) {
      dumped = true;
      FILE* f = fopen((out + "/dump.bin").c_str(), "wb");
      L n[2] = {(L)p.size(), (L)bu.size()};
      float hh[5] = {h, (float)(t + dt), Ly, (float)P["ox"], (float)P["oz"]};
      fwrite(n, 8, 2, f);
      fwrite(hh, 4, 5, f);
      fwrite(p.data(), sizeof(Pt), n[0], f);
      fwrite(bu.data(), sizeof(Bub), n[1], f);
      fclose(f);
      printf("dumped t=%.3f\n", t + dt);
    }
    t += dt;
    steps++;
    if (steps % 50 == 0) {
      printf("  step %d t=%.3f dt=%.4f it=%d vmax=%.1f\n", steps, t, dt, it, mx);
      fflush(stdout);
    }
    if (sv) {
      if (t >= P["tout"]) save();
      tn += 1 / P["fps"];
    }
  }
}
