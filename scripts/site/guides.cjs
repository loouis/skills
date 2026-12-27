// A route through the library starts with a design problem and a visible test.
const guides=[
  {id:'ui-ux-web-design',label:'UI/UX and web design',title:'UI/UX and web design skills for responsive websites',
    focus:['Design a','portfolio site.'],
    description:'Start with the type and layout, then add navigation, focus feedback and a gallery that works with touch, a mouse and a keyboard.',
    lead:'Start with a real headline and your widest piece of work. Check both at phone size before you add any movement. Then try getting through the page using only the keyboard.',
    prompt:'Design a responsive portfolio for a motion designer. Give the work room, keep the project names readable and make every menu item reachable with Tab.',
    next:['made/ice-shard-menu','See how the ice menu works'],
    steps:[
      ['editorial-web-design','Set the grid','Try the same project as a full cover and an inset. Compare the first line break, the caption and how much of the work fits above the fold.'],
      ['ice-shard-menu','Give the menu a clear state','Open the chapters with Enter. Press Escape. The focus should land on the control that opened the list.'],
      ['button-underline','Make a link feel clickable','Move between adjacent links with Tab. An underline can follow the pointer, but the focus indicator has to stay visible on its own.'],
      ['fabric-hover','Give the gallery one movement','Compare silk and canvas on the same image. Check the still version as carefully as the moving one for touch and reduced motion.']
    ]},
  {id:'motion-design',label:'Motion design',title:'Motion design skills for portfolios, logos and showreels',
    focus:['Give a project','its rhythm.'],
    description:'Plan an edit, draw on a logo and choreograph a scroll sequence. See how the timing of a label changes the way each piece of work reads.',
    lead:'A portfolio has two clocks. The viewer sets the pace on a page, and the editor sets it in a film. I check the same handoff in both. Can you tell which piece of work the title belongs to?',
    prompt:'Plan a short showreel and a matching portfolio. Draw on the mark once, let the work hold, then change project names exactly as the next card settles.',
    next:['compare','Compare the motion side by side'],
    steps:[
      ['scroll-card-stack','Keep each title with its card','Scrub back over the join. Colour, label and button should all point to the project sitting on top.'],
      ['scroll-section-reveal','Let the next project arrive','Try the white divider and the hairline border. Pick the version that keeps adjacent pieces of work distinct even when scrolling slowly.'],
      ['logo-mask-motion','Land on the real mark','Hide the moving parts one by one. Check that a passing stroke never draws a neighbour and the last frame matches the artwork.'],
      ['motion-director-film','Make the edit work without sound','Lay out the reveal, hold and cut for each shot. Watch once at normal speed, then check the cuts one frame at a time.']
    ]},
  {id:'creative-coding',label:'Creative coding',title:'Creative coding skills for Claude Code and Codex',
    focus:['Start with','one interaction.'],
    description:'Try a curved Three.js gallery, a rippling poster, a liquid divider and hand-drawn transitions. Adapt an interaction with Codex or Claude Code.',
    lead:'Try the demo before you install the skill. Pick one detail you want to keep, like the delay after you stop scrolling. Give the agent a real page and ask it to preserve that detail at phone and desktop widths.',
    prompt:'Add a liquid divider to one section of my site. Keep the existing layout, let me compare two versions and use a straight edge for reduced motion.',
    next:['compare','Try the liquid dividers'],
    steps:[
      ['threejs-curved-deck','Bend a deck of posters','Drag once slowly, then flick. Watch the bend change direction and trail the motion as the next poster comes to rest.'],
      ['fabric-hover','Move a poster like fabric','Move off the image quickly. Look for a clean return to rest and check that the texture stays attached to the poster.'],
      ['gooey-section-taffy','Connect two sections','Scroll quickly and let go. Watch the slight rebound. Compare it with the heavier release in Honey.'],
      ['gsap-transition-wide-tide','Hide a page swap','The ink needs to cover every edge before the route changes. Check the exact frame of the swap on a portrait screen.'],
      ['vector-masking','Keep overlaps clean','Reveal the paths behind the mask. Look for whole shapes, with gaps created only where one piece should sit behind another.']
    ]},
  {id:'gsap-page-transitions',label:'GSAP page transitions',title:'Six GSAP page transitions with SVG path animation',
    focus:['Pick a','page transition.'],
    description:'Compare six hand-drawn SVG wipes for GSAP. Follow the leading edge, find the fully covered frame and check the reveal on a portrait screen.',
    lead:'The important frame is the one where the page changes. Drag the comparison to one second. The old page should be covered to the corners. Then try each full demo to see the portrait treatment.',
    prompt:'Add an SVG page transition to this site with GSAP. Only swap routes under full cover, keep keyboard focus predictable and skip the wipe for reduced motion.',
    next:['compare','Compare two wipes','#gsap'],
    steps:[
      ['gsap-transition-wide-tide','Wide Tide','Follow the long horizontal runs. The round end leaves the frame before each turn.'],
      ['gsap-transition-diagonal-tide','Diagonal Tide','Check the two opposite corners as the stroke crosses the page on an angle.'],
      ['gsap-transition-double-swell','Double Swell','Watch the space between the two curves. Scrub slowly to see when the gap closes.'],
      ['gsap-transition-figure-eight','Figure Eight','Pause where the loops cross. Check the centre and then the outer corners.'],
      ['gsap-transition-signature-loop','Signature Loop','Trace the small turn of the stroke as it widens from a line into a cover.'],
      ['gsap-transition-suite','Suite','Try the broad tidal sweep as a starting point. Compare the moment the new page first comes into view.']
    ]},
  {id:'blender-water-simulation',label:'Blender water',title:'Blender water simulation, caustics and clear liquid',
    focus:['Make water','read as water.'],
    description:'Choose a Blender workflow for a pour, a product splash, a FLIP sheet or a pool. Separate fluid motion from refraction, bubbles and moving sunlight.',
    lead:'Decide which part of the picture has to move. A stream changes the level in the glass. A pool can feel alive because the light moves across the floor. The screen water study shows the material on test geometry before a full simulation.',
    prompt:'Break this water shot into the moving surface, the light passing through it and the small trapped bubbles. Show a separate test for each before a full bake.',
    next:['made/pool-sunlight','See how I made the pool light'],
    steps:[
      ['water-pouring','Match the stream to the fill','Follow the incoming water, the rising level and a single bubble. Each action has its own speed.'],
      ['water-product-splash','Choose a silhouette','Read the broad sheet from a distance. Add thin rims and broken drops where the edge turns.'],
      ['water-optics-clear-studio','Test the contact with the surface','Compare a drop and an air pocket. Look for a curved contact edge and a highlight that follows it.'],
      ['water-pool-sunlight','Link the light underwater','The bright floor pattern and the shafts above it take their timing from the same moving map.'],
      ['blender-screen-water','Prepare a FLIP study','Check transparent folds and bubble scale on the material test. Use the separate setup steps to prepare and inspect a fluid bake.']
    ]},
  {id:'realistic-ocean-waves',label:'Realistic ocean waves',title:'Realistic ocean waves in Blender from above and below',
    focus:['Build a','breaking wave.'],
    description:'Explore seven Blender skills for a surf shot. Shape a moving barrel, light it from below, cross the waterline and keep a fine wake attached to the fins.',
    lead:'Watch the lip against a fixed point before judging the speed of the camera. Then cross below the surface and check where the light comes through. The same wave has to explain both views.',
    prompt:'Test a travelling barrel from a fixed camera first. Use the same crest for the underwater view and the spray, and leave a fine trail from the back of each fin.',
    next:['made/surf','Follow the seven skills in the surf film'],
    steps:[
      ['blender-barrel-wave','Make the lip travel','Track the crest, the free end of the lip and where it meets the surface. A small forward reach changes the landing without moving the roof.'],
      ['blender-ocean-water','Match the water','Compare open water under the same light, excluding glare and foam. Check shadow colour separately from sunlit water.'],
      ['blender-underwater-barrel','Find the light below','Inspect a clear surface before adding bubbles. Look for the transmitted opening and the darker mirrored wall beneath it.'],
      ['blender-waterline-camera','Bring the lens through the surface','Watch the boundary cross the frame before the drops drain. Compare the dry view to see what is on the lens.'],
      ['blender-wave-spray','Give spray a source','Separate the fine mist leaving the crest from the burst at impact. Watch each pass on its own.'],
      ['blender-surfboard-wake','Keep bubbles on the fins','Follow each trail back to a fin. Once the bubbles leave it, let the water carry them away. Check their size in the final frame.'],
      ['blender-surf-riding','Carry speed through the exit','Compare the board angle and the rider’s compression against the spray front as the surfer comes out.']
    ]}
];
module.exports={guides};
