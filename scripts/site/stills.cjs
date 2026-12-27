// Alternate views already shipped by each public demo. An omitted file
// reuses the existing picture, avoiding a second request for the same view.
const fs = require('node:fs');
const path = require('node:path');
const { esc } = require('./collection.cjs');

const views = {
  'water-pool-sunlight': [
    ['Floor light','floor.jpg','Sunlight ripples across the tiled pool floor. The water above is clear.'],
    ['Sun rays','rays.jpg','Diagonal sunbeams cross the pool, leaving soft shadows on the floor.'],
    ['Both']
  ],
  'blender-polished-chrome': [
    ['Satin','satin.jpg','A satin cylinder and ring reflect a broad, soft band of light.'],
    ['Polish only','polish-only.jpg','The polished metal has sharper edges and still reflects the grey floor.'],
    ['Floor card']
  ],
  'editorial-web-design': [
    ['Page layout','preview.jpg','The Stone and shadow page pairs a sunlit arch with a headline and a short paragraph.'],
    ['Cover']
  ],
  'blender-screen-water': [
    ['Cold · fewer bubbles','cold.jpg','A tall, dark sheet of water and a close-up of its sparse bubbles.'],
    ['Hot · more bubbles','hot.jpg','A tall, dark sheet of water and a close-up of many fine bubbles.']
  ],
  'water-product-splash': [
    ['Raw detail','raw.jpg','Fine grain surrounds the clear water folds in front of the red cylinder.'],
    ['Denoised detail','beauty.jpg','The water folds and red cylinder appear smoother after denoising.']
  ],
  'coastal-interior-render': [
    ['Close-up','detail.png','A bronze arch and fabric sample sit on a pale stone bench against timber.'],
    ['Wide view']
  ],
  'water-optics-clear-studio': [
    ['Drop','droplet.jpg','A round water droplet with a fine silver rim.'],
    ['Cavity','cavity.jpg','A shallow pocket of air forms an uneven outline inside the water.'],
    ['Fold','fold.jpg','A broad fold breaks the silver reflections on a sheet of water.']
  ],
  'branching-rosette': [
    ['Guides','guides.jpg','Fine copper curves branch outward from a central point.'],
    ['Surface','surface.jpg','Jade branches follow the guide curves and end in golden tips.']
  ],
  'blender-barrel-wave': [
    ['Inside','inside.jpg','Daylight shines through the opening of a turquoise wave.'],
    ['In front']
  ],
  'blender-underwater-barrel': [
    ['Clear water','clear.jpg','The underside of a curling wave hangs above clear water.'],
    ['Rolling air'],
    ['0.18 s later','later.jpg','The white plume has spread down and to the left beneath the wave.']
  ],
  'blender-surfboard-wake': [
    ['Air off','quiet.jpg','Three submerged fins with clear water behind the tips.'],
    ['Air on','fins.jpg','Fine bubbles stream from each of the three fin tips.'],
    ['Above the tail','rail.jpg','Two thin trails of foam spread behind the board.'],
    ['Under the board']
  ],
  'blender-ocean-water': [
    ['Below','below.jpg','A surfboard leaves pale trails beneath the blue surface.'],
    ['Above']
  ]
};

function stills(s,root='') {
  if (s.motion || !s.demo || !views[s.id]) return '';
  const rows = views[s.id].map(([label,file,alt]) => {
    if (!file) return [label,null];
    if (!fs.existsSync(path.join(s.dir,'demo',file))) throw Error('Missing still '+s.id+'/demo/'+file);
    return [label,root+s.id+'/demo/'+file,alt];
  });
  return ' data-stills="' + esc(JSON.stringify(rows)) + '"';
}
module.exports = { stills };
