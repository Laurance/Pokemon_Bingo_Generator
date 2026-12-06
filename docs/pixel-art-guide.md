# Pixel art guide

A working method for making pixel-art sprites that look like one family, written to be reused on
any project. The first half covers the craft; the second half is the step-by-step workflow; the end
records the choices made for the Bible bingo characters.

## Part 1: the craft

### Pick the resolution first, and keep it

Resolution is the biggest decision: it sets how long each sprite takes and how much detail it can hold.

| Size | Pixels | Good for | Time per sprite |
| --- | --- | --- | --- |
| 8×8 – 16×16 | 64 – 256 | icons, tiles, tiny game sprites | 5 – 30 min |
| 24×24 – 32×32 | 576 – 1,024 | game characters, items | 30 – 90 min |
| 48×48 – 64×64 | 2,304 – 4,096 | portraits, characters that must be told apart | 1 – 3 h |
| 96×96 and up | 9,216+ | close to real drawing: anatomy, perspective, composition | many hours |

- The work grows with the number of pixels: 32×32 is four times 16×16, not twice.
- Above about 64×64, pixel art turns into ordinary drawing. You need anatomy, perspective and
  composition, and every stray pixel still shows.
- All sprites in a set share one resolution and one scale. Never mix pixel sizes in one picture:
  a sprite scaled 2× next to one scaled 3× is the most common "this looks wrong" mistake.
- When a picture needs more room, such as a group or a person with an animal, keep the **height**
  and widen the canvas in whole steps (for example 64 → 96 → 128). Never shrink the figures.

### Lines

- **Perfect lines** use one fixed step pattern: 1:0 (flat), 1:1 (45°), 2:1, 1:2, 0:1 (upright).
  Use them for most edges.
- **Intermediate lines** alternate steps, such as 2-1-2-1 or 3-2-3-2. They are allowed, but the
  pattern must repeat exactly. Use them sparingly and on purpose.
- For isometric art, use 2:1 (about 26.57°), not 30°.
- **Jaggies** are steps that break the pattern (2-2-1-3-2). They make a line look spiky. Remove
  them unless you want that look.
- **Doubles** are places where a line is two pixels thick by accident, usually at a corner
  (an L-shape of three pixels where two would do). They make outlines heavy and blurry. Keep a
  double only where you want emphasis.

### Curves

- A curve is a series of straight runs whose lengths **grow and shrink steadily**:
  `4-3-2-1-1-2-3-4`, never `4-1-3-2`.
- Avoid a lone single pixel sticking out of a run, which makes a jaggy on a curve.
- Small circles are drawn by hand, not by an algorithm: a 6×6 circle is `2-4-6-6-4-2` wide,
  row by row.

### Clusters and noise

- A **cluster** is a group of pixels of one colour. Big, readable clusters make a clean sprite.
- **Orphan pixels** (a single pixel unlike all its neighbours) read as noise. Each one must be a
  deliberate detail, such as a highlight in an eye or a button.
- **Banding** happens when shade steps run parallel and the same width, like stairs following the
  outline. It flattens the shape. Break it by varying the band widths and letting shades overlap.
- **Pillow shading** (dark all round the edge, light in the middle, ignoring the light source)
  looks amateur. Shade from a direction.

### Light and shading

- Choose **one light source for the whole set** and never change it. The usual choice is top-left
  and slightly in front.
- Two or three shades per material is plenty at 64×64 and below: base, shadow, and maybe a
  highlight. Extra shades add noise, not volume.
- Shadows go where a form turns away from the light and where one form sits under another (under
  the hair, under the chin, under a belt).
- **Dithering** (a checker pattern mixing two colours) suits large flat gradients such as sky or
  water. On small sprites it mostly adds noise, so avoid it on characters.
- **Anti-aliasing** by hand: put one in-between colour pixel where two colours meet on a curve, to
  soften the step. Do it on the inside of a shape only, never on the outline against a background
  you don't control (the sprite will sit on any background).

### Outlines

- A dark outline keeps a sprite readable on any background. Use one consistently across the set.
- Prefer a **coloured outline** (a very dark version of the colour it borders, "sel-out") over pure
  black. It looks softer, and black can stay for eyes.
- Outlines that do not touch diagonally at corners (4-connected) look cleaner than full 8-connected
  ones, and they avoid doubles.
- Inside a sprite, separate parts with a shade, not a full line, where you can.

### Colour

- Think in **HSL**: hue (0–360: red 0, yellow 60, green 120, cyan 180, blue 240, magenta 300),
  saturation (0 = grey), lightness (0 = black, 100 = white).
- **Hue shifting** makes colours feel alive. As a colour gets lighter, move its hue towards yellow
  (warm light). As it gets darker, move its hue towards blue or purple (cool shadow), and raise the
  saturation a little. A ramp that only changes lightness looks dull and muddy.
- Keep a **limited palette** (16–32 colours for a small set, or a fixed list of base colours each
  turned into a short ramp for a large one) and reuse its ramps everywhere. That shared palette is
  most of what makes sprites look like one family.
- Ready-made palettes on Lospec (lospec.com/palette-list) are a good start: for example
  "Endesga 32", "Resurrect 64" or "AAP-64".
- Check contrast: squint, or view the sprite in greyscale. If the parts merge, the values are too
  close.
- Low contrast makes a sprite look flat; very high contrast draws the eye to every detail. Keep the
  strongest contrast for the face and the one item that identifies the character.

### Readability

- Test every sprite at **1× (real size)**, not only zoomed in. If it cannot be recognised at 1×,
  simplify it.
- The **silhouette test**: fill the sprite with one flat colour. The pose and the main item should
  still be recognisable.
- Exaggerate what identifies the character: a crown is a few pixels too tall, a staff is longer than
  real life. Small sprites need cartoon proportions.
- One idea per sprite. A character is identified by one strong feature (an item, a hat or a colour),
  backed up by one or two small ones.

### Tiles (backgrounds, floors, terrain)

- Small tiles cannot show every blade of grass or grain of sand. Show the **pattern** instead:
  which way clumps point, how many colours, how big the clusters are.
- Build a reference board of tiles you like and study them: how many colours, what shapes, which
  direction?
- Make several variations of each tile and mix them at random, so the grid does not show.
- Fix repeated details by hand: a feature that repeats every 16 pixels becomes an obvious pattern
  across a whole screen.

### Export and display

- Keep the **1× master** as the source and scale up only on export, by a whole number (×2, ×4, ×8)
  using nearest-neighbour. Any other scaling or smoothing blurs the pixels.
- In a browser, add `image-rendering: pixelated;` to any `<img>` or canvas showing pixel art.
  Otherwise the browser smooths it when it scales.
- PDF and print tools usually smooth images, so give them a pre-scaled export (for example ×8)
  rather than the 1× master.
- Use PNG with a transparent background. Never use JPEG: it adds blurry artefacts around every
  edge.

### Tools

- **Aseprite** (paid, the standard), **LibreSprite** (free fork), **Pixelorama** (free, open
  source), **Piskel** (free, in the browser).
- Turn on pixel-perfect mode for the pencil (it removes doubles while drawing), a grid at the
  sprite's size, and a second preview window at 1×.

### Further reading

- Pedro Medeiros (saint11.org): short illustrated tutorials on lines, shading and animation.
- Raymond Schlitter (slynyrd.com, "Pixelblog"): long guides on palettes, characters and tiles.
- Lospec (lospec.com): palettes and tutorial index.
- MortMort and Brandon James Greer (YouTube): video walk-throughs, including hue shifting.

## Part 2: the workflow

Use these steps for any new set of sprites.

1. **Brief.** Write what the set is for, where it will be shown and at what size, and how many
   sprites there will be.
2. **Pick the format.** Choose the resolution (see the table), the canvas rule for wider pictures,
   the light source and the outline style. Write them down in a "set rules" section (like the one
   below) before drawing anything.
3. **Make the palette.** Pick the base colours and turn each into a hue-shifted ramp (skin tones, hair, cloth, metal,
   wood, outline). All sprites draw only from this palette.
4. **Build the template.** Draw one base figure (or tile) that every sprite starts from: the same
   head size, body, hand and foot positions. For people, make it symmetric so that only the parts
   that identify each character differ.
5. **Make the identity sheet.** For each sprite, list what makes it unique: an item, headwear, hair,
   beard, clothing colours, or a companion. Check that **no two rows are the same**. This sheet
   (a CSV) is the spec. Agree on it before drawing.
6. **Draft.** Make every sprite from the template and its row in the sheet.
7. **Review as a set.** Put all the sprites on one contact sheet, at 1× and zoomed. Look for:
   - sprites that could be mistaken for each other;
   - an item or colour that stands out from the family style;
   - jaggies, doubles, orphan pixels, banding.
8. **Polish by hand.** Use a pixel editor on the drafts that need it. Keep the 1× master as the
   source of truth.
9. **Export.** Save the 1× masters plus a whole-number upscale for screens and print.

## Part 3: Bible characters (this project)

The set rules for the Bible bingo sprites, made with the workflow above.

- **Purpose:** one picture per person on the Bible bingo cards and game screen.
- **Resolution:** 64×64 for one person. 64×64 holds a face, a beard, a headdress and one held item
  clearly, which is all a bingo picture needs; 96×96 would more than double the work per sprite
  without making them easier to tell apart at card size.
- **Wider pictures:** when the story needs more than one figure, or a large animal, the height stays
  64 and the width grows in 32-pixel steps: 96×64 or 128×64. The figures stay the same size.
- **Template:** a chibi figure (big head, short body) facing forward, symmetric left to right: the
  same head, hand and foot positions in every sprite. Only hair, beard, headwear, clothing colours
  and the held item change.
- **Light:** from the top left. **Outline:** 1 px, coloured (sel-out), 4-connected.
- **Identity sheet:** `images/bible/pixelart/characters.csv`, one row per person, with the feature
  that makes each one unique.
- **Generator:** `scripts/pixelart/bible_sprites.py` draws every sprite from the template and its
  row, and checks that no two rows look the same. Outputs go to `images/bible/pixelart/`:
  `sprites/` (1× masters), `x8/` (512-pixel exports for the app and the PDF cards) and
  `contact-sheet.png` (the review sheet).
- **Palette:** `scripts/pixelart/palette.py`. About 45 base colours (skin, hair, cloth, metals),
  each turned into a 4-shade ramp: coloured outline, shadow (hue towards blue), base, light (hue
  towards yellow).
- **Items:** `scripts/pixelart/items.py`. Every held object is a hand-drawn letter grid, drawn for
  the right hand and mirrored for the left.

To change a character, edit their row in the CSV (or an item's grid) and run
`python scripts/pixelart/bible_sprites.py <slug>`. To check the whole set, run it with no slug
and open `contact-sheet.png`.

Known weak spots in the first draft, to polish by hand:

- Small held items (apple, arrow, ring, egg, quill) are hard to read at 1×. Make them bigger or
  move them to the front pose.
- People with a black beard and hair under a headwear can look alike at 1×. Their items and
  clothes tell them apart, but the faces don't.
