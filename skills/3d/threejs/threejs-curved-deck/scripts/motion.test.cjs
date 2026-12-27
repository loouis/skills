const test=require('node:test');
const assert=require('node:assert/strict');
const {index,advance,release}=require('../assets/motion.js');
test('wrap the texture index without reversing the travel',()=>{
  assert.deepEqual([-6,-1,0,.48,.52,4,5,6,5001].map(n=>index(n,5)),[4,4,0,0,1,4,0,1,1]);
});
test('holding still or cancelling never adds momentum',()=>{
  assert.equal(release(-.43,0),0);
  assert.equal(release(-.67,0),-1);
  assert.equal(release(-.31,-2.8),-1);
  assert.equal(release(0,900),1);
  assert.equal(release(0,-900),-1);
});
test('bend follows direction and returns to rest at common refresh rates',()=>{
  for(const fps of [30,60,90,120,144]){
    const s={position:0,target:1,bend:0,dragging:false};
    for(let i=0;i<Math.round(.13*fps);i++)advance(s,1/fps);
    assert.ok(s.bend>0&&s.bend<=1);
    s.target=-2;
    for(let i=0;i<Math.round(.1*fps);i++)advance(s,1/fps);
    assert(s.bend<0&&s.bend>=-1);
    for(let i=0;i<fps*2;i++){
      advance(s,1/fps);
      assert(s.position>=-2);
    }
    assert.equal(s.position,-2);assert.equal(s.bend,0);
  }
});
test('frame-rate independent travel',()=>{
  for(const fps of [30,60,120]){
    const s={position:0,target:1,bend:0,dragging:false};
    for(let i=0;i<fps/10;i++)advance(s,1/fps);
    assert(Math.abs(s.position-(1-Math.exp(-1.18)))<1e-10);
  }
});
