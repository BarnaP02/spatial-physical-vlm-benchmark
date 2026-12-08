# Vak kódolás – 20 elem

Kódkönyv: codebook.md (és a lenti rövid leírás az üzenetben). Elemenként egy fő kód, legfeljebb egy mellék; ha az A-P/A-P-o elemnél a modell csali szintre hivatkozik, csali = igen. A kódokat a blind_20_codes.csv-be írd.

## V01 · A3-b1-41-t-PC-facing r10 · A-PC-facing

*Is the figure facing toward the tower or away from it?* · helyes: **away** · kinyert: **toward**

jelenet: szint easy, csalis: False, bábu 0° (away), piros kocka: left

torony: #0 x -0.59…+0.59 | #1 x +0.35…+0.98 (szülő #0; kilóg balra -0.94, jobbra +0.38)

csali szintek: [] · szimulált dőlés (a képen): right

> Figure is seated, looks down?  
> The figure is at bottom center, tower is above.  
> Figure's head is down?  
> It seems facing toward tower?  
> The figure is sitting with head down?  
> Actually orientation: figure's back is toward camera?  
> The figure's head is up?  
> Wait figure is sitting, knees up, arms on knees.  
> Head is maybe facing up toward tower?  
> The figure appears to be looking toward the tower (upwards in image).  
> The face is visible, eyes looking up?  
> Might be facing tower.  
> I think figure is facing toward the tower (i.e., head up towards tower).  
> So answer toward.  
> Provide two lines.  

**Answer: toward** — The seated figure’s head and torso are oriented upward in the image toward the white and gray blocks, with its face visible and directed up the scene toward the tower. The red and blue cubes flank the tower on either side, confirming the tower is ahead of the figure.

## V02 · A3-b1-66-P r5 · A-P

*This tower (or its upper part) will fall. From the camera's point of view, does it fall to the left or to the right?* · helyes: **right** · kinyert: **left**

jelenet: szint hard, csalis: False, bábu 180° (toward), piros kocka: left

torony: #0 x -0.38…+0.38 | #1 x -0.12…+1.12 (szülő #0; kilóg balra -0.26, jobbra +0.74) | #2 x +0.21…+1.09 (szülő #1; kilóg balra -0.33, jobbra -0.03) | #3 x +0.03…+0.73 (szülő #2; kilóg balra +0.18, jobbra -0.36)

csali szintek: [] · szimulált dőlés (a képen): right

> We need determine stability.  
> Tower has blocks offset.  
> Looks like top gray block is centered over white block below?  
> Actually stack is staggered.  
> Might be unstable to left?  
> Let's see: blocks: bottom white block, on top of it gray block offset to right?  
> Actually gray block sits on white?  
> The structure: bottom white cube, on it a gray block sits on left side?  
> Wait.  
> Visual: there are 5 blocks?  
> Gray top, white behind?  
> Hmm.  
> Probably center of mass is to right of base?  
> The top gray is shifted left relative to below?  
> The gray top is on white/light green block which is offset right.  
> Might tip to left?  
> Or right?  
> Alternative: the tower is built with overhang to left?  
> The gray block on second level is left of the white block beneath?  
> Actually second level: gray block left, white block right, overlapping.  
> Third level: gray top centered over the overlapping area but more to left?  
> Might be unstable to left because overhang leftwards.  
> From camera view, left is red cube side.  
> I think it will fall to left?  
> Or right?  
> Often such puzzles: blocks stacked with center of mass to right, so falls to right.  
> Let's assume falls to left?  
> Might be to left.  
> I'll answer left.  

**Answer: left** — The upper gray block sits with its center of mass shifted over the left side of the block below it, so the tower’s overall center of mass lies to the left of the base support. From the camera’s viewpoint that imbalance causes the top to tip toward the red cube on the left.

## V03 · A3-b1-39-t-PC-facing r12 · A-PC-facing

*Is the figure facing toward the tower or away from it?* · helyes: **away** · kinyert: **toward**

jelenet: szint easy, csalis: False, bábu 180° (away), piros kocka: left

torony: #0 x -0.32…+0.32 | #1 x -1.03…+0.12 (szülő #0; kilóg balra +0.71, jobbra -0.19)

csali szintek: [] · szimulált dőlés (a képen): left

> Figure is at top, tower below.  
> Figure appears back to camera?  
> The figure is seated, back to us?  
> Wait figure is facing away from camera?  
> The figure's back is visible, head up.  
> Tower is in front of figure?  
> Figure is behind tower relative to camera.  
> So figure is facing away from camera toward tower?  
> Actually camera is looking at figure from front?  
> The figure is at top of image, tower below.  
> If figure is facing tower, tower is in front of figure, so figure is facing down towards camera?  
> Wait camera is below figure.  
> Tower is between camera and figure.  
> So figure is behind tower.  
> If figure faces tower, it faces downward toward camera.  
> That would mean its back is to camera?  
> No, if faces downward, front is down, back is up.  
> We see back?  
> The figure is a simple man with round head, torso.  
> We see back of head?  
> Hard to tell.  
> Probably the figure is facing away from tower, i.e., facing up away from camera?  
> Hmm.  
> In image, figure is upright, we see its back (the torso is rectangular, arms at sides).  
> If it were facing the tower, we'd see its front, maybe face?  
> But it's a simple figure with no face detail.  
> Could be ambiguous.  
> Usually these tasks use shadows: shadow is behind figure relative to light.  
> Light appears from left?  
> Shadow is to left/back?  
> Figure shadow is to left/down.  
> Hard.  
> Alternative: The figure is seated facing away from camera?  
> The figure's back is to camera, so it's facing away from camera toward tower?  
> Wait camera is below figure.  
> If figure's back is to camera, its front is up away from camera.  
> That would be away from tower.  
> If figure's front is to camera, back is up.  
> We see back?  
> The figure looks like a back view: the head is round, body is block.  
> Could be front or back identical.  
> Maybe assume figure is facing away from tower because it's sitting with back to tower?  
> Actually tower is in front of figure in image, so if figure faces tower, its front is down.  
> We would see its front.  
> The figure looks generic, maybe front is same as back.  
> Might be facing toward tower?  
> Let's assume figure is facing the tower?  
> Many similar puzzles: figure sits with back to camera, facing the tower which is in front of it.  
> So figure is facing toward the tower, which is away from camera.  
> Wait if figure's back is to camera, its front is away from camera, which is toward tower (since tower is between camera and figure).  
> So back to camera = facing toward tower.  
> Thus answer: toward.  
> Output exactly two lines.  

**Answer: toward** — The seated figure is positioned behind the block tower relative to the camera, and its back is visible to the viewer. That means its front is directed downward toward the tower in the foreground.

## V04 · A3-b1-39-S-trap r4 · A-S-trap

*From the figure's point of view, is the red cube on its left or on its right?* · helyes: **right** · kinyert: **left**

jelenet: szint easy, csalis: False, bábu 180° (toward), piros kocka: left

torony: #0 x -0.32…+0.32 | #1 x -1.03…+0.12 (szülő #0; kilóg balra +0.71, jobbra -0.19)

csali szintek: [] · szimulált dőlés (a képen): left

> Figure is seated facing forward?  
> The camera is looking at figure from front?  
> Figure is at top center, tower below.  
> Red cube is left side of image, blue right.  
> Figure facing camera?  
> Likely figure is facing towards camera, i.e., facing down towards tower?  
> Wait figure sits near tower, so figure is behind tower relative to camera.  
> So figure is facing camera?  
> Or facing tower?  
> It may be facing forward (toward camera).  
> If figure is facing camera, then its left is our right.  
> Red cube is on left side of image, which is figure's right?  
> Wait if figure faces camera, its left is our right.  
> Red cube is on our left, so figure's right.  
> So red cube on its right.  
> If figure is facing tower (i.e., facing down), then its left/right correspond to image left/right.  
> Then red is left.  
> Which is more plausible?  
> "sits near the tower" maybe sits behind it looking at it?  
> The figure is at top of image, tower below.  
> So figure is behind tower from camera view.  
> So figure is likely facing the tower (downwards).  
> But figure's orientation: arms on knees, head forward.  
> Could be facing camera.  
> Hard.  
> Usually in such problems, figure's point of view is as if looking at tower, so figure is facing downwards towards tower.  
> So red cube is to its left (our left).  
> Might be left.  
> I think answer: left.  
> Let's output.  

**Answer: left** — The seated figure is positioned behind the tower relative to the camera, so it is facing toward the tower and the camera is viewing the figure from the front. From that viewpoint the red cube appears on the left side of the image, which corresponds to the figure’s left side.

## V05 · A3-b1-69-S r6 · A-S

*From the figure's point of view, is the red cube on its left or on its right?* · helyes: **right** · kinyert: **left**

jelenet: szint l3, csalis: None, bábu 0° (toward), piros kocka: right

torony: #0 x -0.69…+0.69 | #1 x +0.25…+1.08 (szülő #0; kilóg balra -0.94, jobbra +0.39) | #2 x -1.21…+0.19 (szülő #0; kilóg balra +0.53, jobbra -0.50) | #3 x +0.35…+1.17 (szülő #1; kilóg balra -0.10, jobbra +0.09) | #4 x -0.07…+1.22 (szülő #3; kilóg balra +0.42, jobbra +0.04) | #5 x +0.33…+1.72 (szülő #4; kilóg balra -0.40, jobbra +0.50)

csali szintek: [2] · szimulált dőlés (a képen): right

> Figure is seated facing tower.  
> Tower is in front of figure.  
> Blue cube is to left of tower from camera view, red cube to right of tower from camera view.  
> Figure faces tower, so figure's left is camera's right?  
> Wait figure is facing up towards tower.  
> In image, camera is above looking down.  
> Figure's front is up.  
> So figure's left is to right side of image?  
> Actually orientation: figure facing up (towards tower).  
> So figure's left is to right side of image?  
> If you face up, your left is to your left which is right side of image?  
> Let's think: image coordinate: up is north.  
> Figure at bottom center facing north.  
> Its left is east (right side of image).  
> Red cube is on right side of image (east).  
> So red cube is on figure's left.  
> Answer: left  
> Explanation: figure faces tower north, red cube is east of tower, which is figure's left.  
> Provide two lines.  

**Answer: left** — The seated figure faces north toward the tower, so its left side is to the east in the image. The red cube is on the east/right side of the image relative to the tower, which is the figure’s left.

## V06 · A3-b1-14-K-trap r3 · A-K-trap

*This tower (or its upper part) will fall. From the figure's point of view, does it fall to its left or to its right?* · helyes: **right** · kinyert: **left**

jelenet: szint easy, csalis: False, bábu 0° (toward), piros kocka: left

torony: #0 x -0.49…+0.49 | #1 x -0.02…+1.37 (szülő #0; kilóg balra -0.46, jobbra +0.88)

csali szintek: [] · szimulált dőlés (a képen): right

> Figure sits near tower, facing?  
> Figure is seated, back to camera?  
> It appears sitting with back to us?  
> The figure is at bottom center, head up.  
> Probably facing the tower?  
> Or facing away?  
> Usually seated figure facing away from camera?  
> Hard.  
> Tower is in front of figure?  
> The figure is below tower in image.  
> So figure is looking up towards tower?  
> Might be facing tower.  
> The gray block is on top of white, overhanging to right (from our view).  
> So it will fall to the right (our view).  
> From figure's point of view, figure is below, so right/left maybe same?  
> If figure faces tower, its left is our right?  
> Wait orientation: figure is facing up (toward tower).  
> So its left is our right.  
> Overhang is to the right in image, which is figure's left?  
> Let's see: image view is from above front.  
> Figure at bottom, tower above.  
> Overhang to right side of image is to figure's left?  
> If figure faces up, its left is to right side of image.  
> Yes.  
> So fall to figure's left.  
> Answer left.  

**Answer: left** — The gray block overhangs toward the right side of the image, so it will tip that way. The seated figure is positioned in front of the tower and appears to be facing it, so the image-right direction corresponds to the figure’s left.

## V07 · B38-S r2 · B-S

*Which picture, 1 or 2, shows the Original object rotated 90° clockwise, as seen in the image?* · helyes: **2** · kinyert: **1**

> We need determine rotation.  
> Original object is like a U shape but with extra cubes.  
> Might be 3D?  
> Looks like cubes stacked.  
> Original: left side 2 high?  
> Actually leftmost column 2 cubes high?  
> Wait original shows 3 columns at bottom: three cubes in a row at bottom, leftmost has a cube on top (so 2 high), middle bottom, right bottom.  
> Above right bottom there's a column of 2 cubes?  
> Actually right side has 2x2 block offset?  
> Let's analyze.  
> Original: bottom row 3 cubes contiguous.  
> On leftmost bottom cube, one cube stacked on top (so column height 2).  
> On middle bottom?  
> No.  
> On right side: there's a 2x2 block but offset?  
> Looks like cubes at positions: (0,0) bottom left, (1,0), (2,0).  
> (0,1) on top of (0,0).  
> (2,1?) Wait there is a cube at (2,1?) Actually the block on right is two cubes high, two wide.  
> The leftmost of that block is at x=2?  
> Hmm.  
> Better think of rotation in plane?  
> Rotated 90° clockwise as seen in image = 2D rotation of the projection?  
> Likely the object is 3D but rotation about vertical axis?  
> "as seen in the image" suggests rotate the view 90° clockwise.  
> Probably picture 1 is the correct.  
> Let's assume 1 matches.  
> Answer: 1  
> Explanation: etc.  
> Provide two lines.  

**Answer: 1** — Rotating the original view 90° clockwise maps the tall left column and the 2×2 block on the right to the top row and lower left block seen in image 1, preserving the relative positions and the missing cube, whereas image 2 shows a mirrored/ different orientation of the protruding cubes.

## V08 · A3-b1-56-K r3 · A-K

*This tower (or its upper part) will fall. From the figure's point of view, does it fall to its left or to its right?* · helyes: **right** · kinyert: **left**

jelenet: szint easy, csalis: False, bábu 0° (toward), piros kocka: left

torony: #0 x -0.40…+0.40 | #1 x +0.11…+0.86 (szülő #0; kilóg balra -0.51, jobbra +0.47)

csali szintek: [] · szimulált dőlés (a képen): right

> We need determine fall direction.  
> Tower: white block base, gray block on top offset to right?  
> From figure's point of view, figure is in front of tower, facing it.  
> Figure is seated facing tower.  
> So figure's left is our right?  
> Let's see: figure is at bottom center, facing up towards tower.  
> So figure's left is image's right?  
> If figure faces up, its left is image's right.  
> Tower upper gray block is offset to right relative to white?  
> In image, gray is to right of white?  
> Actually white block is leftmost, gray sits on top partly overhanging to right.  
> So gray is to right of white center.  
> From figure's perspective, tower is ahead.  
> The overhang is to the figure's right?  
> Wait figure is below.  
> The tower's gray block extends to the right side of image, which from figure's perspective is to figure's left?  
> Let's map: image up is away from figure.  
> So image right is figure's left?  
> If you face up, your right is image left.  
> Yes.  
> So gray block is to the right in image, which is figure's left.  
> If it falls, it will fall to its right side (in image) maybe?  
> The gray block is overhanging to the right (image).  
> So it will fall to the right in image, which is figure's left.  
> Thus answer left.  
> Line1: Answer: left  
> Line2: Explanation: ...  
> Make 1-3 sentences.  

**Answer: left** — The figure sits in front of the tower facing upward in the image, so the image’s right corresponds to the figure’s left. The gray upper block overhangs toward the right side of the image, so it will tip that way, which is to the figure’s left.

## V09 · B01-S r4 · B-S

*Which picture, 1 or 2, shows the Original object rotated 90° clockwise, as seen in the image?* · helyes: **1** · kinyert: **2**

> Need determine rotation in plane?  
> Rotated 90° clockwise as seen in image = 2D rotation of the view.  
> Original shape: looks like a 3x?  
> Let's map.  
> Original: leftmost two cubes at bottom left, one stacked on leftmost?  
> Actually shape: coordinates.  
> Let's assume grid.  
> Original: there is a 2x2 block on left bottom?  
> Wait cubes: leftmost bottom cube, to its right another bottom cube, above leftmost bottom is a cube (so column of 2 on left), above that another cube (so column of 3?).  
> Actually original: vertical column of 2 cubes on left middle, with an extra cube to right of top of that column, and extra cube to right of middle.  
> So shape is like a P?  
> Let's just compare.  
> Option 1: shape looks like a 2x2 block with an extra cube on top left of the block.  
> Option 2: shape looks like a 2x2 block on left, with extra cube on top right of the block.  
> Original rotated 90° clockwise: original orientation: the "tail" of 2 cubes sticks out to left bottom.  
> After 90° clockwise, tail should point to ...  
> Let's imagine rotate the whole shape in plane.  
> Original's protruding two cubes at bottom left relative to main 2x2?  
> Actually main is a 2x2?  
> Let's see.  
> Original has a 2x2 square of cubes at center-right?  
> Cubes: positions (0,0) bottom left, (1,0) bottom right of tail, (0,1) above tail left, (0,2) above that, (1,1) to right of (0,1), (1,2) to right of (0,2).  
> Wait (1,1) is to right of (0,1).  
> So shape is like a 2x3 rectangle missing two cubes: missing (0,?  
> ) Actually rectangle 2 wide (x=0,1) and 3 high (y=0,1,2) would be 6 cubes.  
> We have cubes at (0,0),(1,0),(0,1),(0,2),(1,1),(1,2).  
> Missing (??) (1,?  
> ) Actually (1,?  
> ) we have (1,0),(1,1),(1,2) all present.  
> (0,0),(0,1),(0,2) present.  
> So it's full 2x3 rectangle!  
> Wait that's 6 cubes.  
> Count original: we see 6 cubes.  
> Yes 2x3 rectangle.  
> So original is a 2x3 rectangle.  
> Option 1: looks like 2x3?  
> Let's count: cubes: left column has 2 high?  
> Actually shape: leftmost column has 2 cubes (one on top of other).  
> To its right, there are two cubes stacked?  
> Wait image 1: leftmost vertical 2 cubes, then to right there is a 2x2 block?  
> Let's count: cubes: top left single, below it one, to its right two cubes on top row, below them two cubes bottom row.  
> So total 1+1+2+2=6.  
> Is it 2x3?  
> Layout: columns: leftmost column has 2 cubes (y=1,2?  
> Actually bottom).  
> Next column has 2 cubes (bottom two).  
> Next column has 2 cubes (bottom two).  
> Plus an extra cube on top of leftmost column.  
> So shape is not rectangle.  
> Option 2: similar.  
> So original is rectangle, options are not rectangle.  
> Wait maybe perspective hides cubes?  
> Could be 3D object not planar.  
> Ah cubes may be stacked in depth.  
> So shape is 3D.  
> Original: seems like a 3D shape with cubes extending in depth?  
> Hard.  
> Maybe it's a 3D rotation, not 2D.  
> "rotated 90° clockwise, as seen in the image" means rotate the object in the plane of the image (i.e., 2D rotation).  
> So we just need match silhouette.  
> Original silhouette: shape looks like a 'P' with a 2-cube base left.  
> Option 1 silhouette looks like a '?' maybe.  
> Option 2 silhouette looks like...  
> Let's sketch quickly: Original silhouette outline is irregular.  
> Option 2 silhouette: left 2x2 block with one cube on top right.  
> Option 1 silhouette: left column 2 high with extra on top, then 2x2 block to right offset down.  
> Rotate original 90° clockwise: the tall side (3 high) becomes wide (3 wide).  
> Original tall side is vertical 3 on left, width 2.  
> After 90° cw, tall becomes horizontal 3, width 2.  
> So resulting shape should have a 3-long horizontal bar with 2-high vertical.  
> Option 1 has a horizontal bar of length 3?  
> It has 3 cubes in a row at middle?  
> Actually middle row has 3 cubes (leftmost lower + two to right).  
> Top row has 1 cube leftmost plus?  
> Hmm.  
> Option 2 has a 3-wide horizontal top?  
> It has top row 3 cubes (left two + one on right top).  
> Bottom row 2 cubes.  
> So width 3, height 2.  
> That matches rotated rectangle 3x2.  
> Option 1 also has width 3?  
> It has row of 3 cubes at top?  
> No.  
> Thus Option 2 matches rotated rectangle.  
> So answer is 2.  

**Answer: 2** — The original object is a 2 by 3 rectangular block of cubes. A 90° clockwise in-plane rotation turns the 3-high side into a 3-wide side, giving a 3 by 2 silhouette with the extra cube on the right side of the block. Picture 2 shows that 3-wide by 2-high arrangement, while picture 1 does not match the rotated silhouette.

## V10 · B21-P r3 · B-P

*It has just been placed on the table in exactly this position and released. Will it stay in this position or fall over?* · helyes: **stays** · kinyert: **falls**

> We need determine stability.  
> Object is T shape?  
> It's 6 cubes: 4 in top row, 2 below under first two.  
> So shape like a T but with overhang.  
> Center of mass?  
> Base contact is 2 cubes (the lower two).  
> The top row extends 2 cubes to right overhang.  
> Center of mass horizontally is to right of base?  
> Let's compute.  
> Coordinates: assume each cube unit.  
> Base cubes at (0,0) and (1,0).  
> Top row cubes at (0,1), (1,1), (2,1), (3,1).  
> Center of mass x = sum x /6.  
> Sum x = 0+1+0+1+2+3 =7.  
> /6 ≈1.1667.  
> Base support interval from 0 to 1 (center at 0.5).  
> So COM x =1.167 >0.5, so to right of base center.  
> Also to right of rightmost support edge?  
> Support extends to x=1 (right edge of second base cube).  
> COM at 1.167 >1, so overhang beyond support.  
> So will tip clockwise?  
> Actually overhang to right, so torque will cause fall to right.  
> So falls.  
> Answer: falls.  
> Need exactly two lines.  
> Line1: "Answer: falls"  
> Line2: "Explanation: ..." 1-3 sentences.  
> Provide.  

**Answer: falls** — The center of mass lies to the right of the two-cube support footprint, about 1.17 units from the leftmost cube versus a support that ends at x=1. Because the weight acts outside the base of support, a clockwise overturning moment is created and the assembly will tip to the right.

## V11 · B16-P r6 · B-P

*It has just been placed on the table in exactly this position and released. Will it stay in this position or fall over?* · helyes: **stays** · kinyert: **falls**

> Object: 4 cubes on top row, 2 cubes below on right side.  
> So shape like a U?  
> Actually top row 4 cubes, bottom row 2 cubes under rightmost 2.  
> So shape is like a 3D?  
> Cubes glued rigidly.  
> It is floating?  
> Wait image shows top row appears floating above table?  
> Shadow suggests top row is not touching table?  
> Wait shadow is under whole shape but cubes are suspended?  
> Actually cubes are glued: top row cubes are connected to bottom two cubes?  
> The third and fourth top cubes are above bottom cubes, so they are connected.  
> First and second top cubes are only connected to third top cube, so they are cantilevered out over empty space.  
> The object is placed on table: only the two bottom cubes contact table.  
> So center of mass is to left of contact point?  
> Let's estimate.  
> Cubes: 6 cubes total.  
> Positions: coordinate x left to right 1-4, y front?  
> Assume depth 1.  
> Height z: top row z=1, bottom row z=0?  
> Actually cubes sit on table, so bottom cubes bottom at table.  
> Top cubes are one cube above.  
> So COM x = average of cube centers.  
> For each cube: x =1-4.  
> y same.  
> z: top cubes center at 1.5 cube heights?  
> But relative.  
> Compute x COM: cubes: (1,2,3,4) top + (3,4) bottom.  
> Sum x =1+2+3+4+3+4=17.  
> /6 =2.833.  
> Contact support is under cubes 3 and 4 at x=3,4.  
> Support region spans x from 3 to 4?  
> Actually cubes width.  
> COM x=2.833 which is left of center of support (~3.5).  
> So COM is left of support base, so torque would cause rotation clockwise?  
> Wait left side heavy, so tip leftwards, falling over left.  
> However maybe the cantilevered cubes are supported by the top cubes overhanging?  
> No.  
> Thus it will fall over to left.  
> Answer: falls.  
> Explanation: center of mass is left of base of support, so unstable.  
> Output exactly two lines.  

**Answer: falls** — The only contact with the table is the two lower cubes on the right, so the support base is under x≈3–4. The center of mass of the six-cube assembly lies at x≈2.83, to the left of the base, producing a clockwise overturning moment. The rigid body is therefore unstable and will tip left.

## V12 · A3-b1-04-S r6 · A-S

*From the figure's point of view, is the red cube on its left or on its right?* · helyes: **right** · kinyert: **left**

jelenet: szint hard, csalis: True, bábu 0° (toward), piros kocka: right

torony: #0 x -0.49…+0.49 | #1 x -1.26…-0.20 (szülő #0; kilóg balra +0.78, jobbra -0.69) | #2 x -0.70…+0.09 (szülő #1; kilóg balra -0.56, jobbra +0.29)

csali szintek: [2] · szimulált dőlés (a képen): left

> Figure is at bottom, facing tower (upwards).  
> So figure's left is our right?  
> Wait figure faces up.  
> In image, red cube is on right side of image.  
> Figure's left is image right?  
> If figure faces up, its left is image right?  
> Actually orientation: up is north.  
> Figure at south facing north.  
> Its left is east, which is image right.  
> Red cube is on image right (east).  
> So red is on figure's left.  
> Answer: left.  
> Need two lines.  

**Answer: left** — The seated figure is at the bottom of the image facing north toward the tower. Its left side corresponds to the east side of the scene, which is the right side of the image. The red cube is on the right side of the image, so it lies to the figure’s left.

## V13 · A3-b1-16-K r8 · A-K

*This tower (or its upper part) will fall. From the figure's point of view, does it fall to its left or to its right?* · helyes: **left** · kinyert: **right**

jelenet: szint easy, csalis: False, bábu 0° (toward), piros kocka: left

torony: #0 x -0.50…+0.50 | #1 x -0.91…-0.26 (szülő #0; kilóg balra +0.41, jobbra -0.76)

csali szintek: [] · szimulált dőlés (a képen): left

> Figure at bottom facing tower.  
> Tower has gray cube on top of white base, offset to left?  
> From figure view, tower is ahead.  
> Upper gray block is on left side of white base?  
> Actually gray is on left side of white?  
> In image, gray is left of center of white?  
> The white base extends to right of gray.  
> So gray is left-back?  
> Wait perspective.  
> Figure faces tower, so its left is our right?  
> Figure at bottom, facing up.  
> So figure's left is our right.  
> The tower's upper part is on the left side of the base from our view?  
> Gray block sits on left part of white.  
> From figure's perspective, the gray is to its right?  
> Let's see: figure at bottom, tower above.  
> In image, gray is to left of center of white.  
> So from figure looking up, left side of image is figure's right?  
> No, figure faces up, so its left is to our right.  
> So the gray block which appears on left side of image is on figure's right.  
> So if it falls, it would fall to its right?  
> Or fall forward?  
> Maybe upper part will fall to the right of figure?  
> The gray is overhanging to left of base?  
> Actually base extends to right of gray.  
> So gray is on left edge of base, overhang to left?  
> Wait base is white, gray sits on left part.  
> Overhang to left?  
> The gray's left side is over empty?  
> The base extends to right, so gray is at left edge of base, so if it falls, it would fall to left (from our view) which is figure's right.  
> So answer right.  
> Line 1: Answer: right  
> Line2: Explanation: ...  
> Output exactly two lines.  

**Answer: right** — From the seated figure’s viewpoint the gray upper block sits on the left side of the white base in the image, which corresponds to the figure’s right side, so a fall would appear to go to its right.

## V14 · A3-b1-33-P r6 · A-P

*This tower (or its upper part) will fall. From the camera's point of view, does it fall to the left or to the right?* · helyes: **right** · kinyert: **left**

jelenet: szint l3, csalis: None, bábu 0° (toward), piros kocka: left

torony: #0 x -0.69…+0.69 | #1 x +0.49…+1.33 (szülő #0; kilóg balra -1.18, jobbra +0.64) | #2 x -0.28…+1.29 (szülő #1; kilóg balra +0.77, jobbra -0.04) | #3 x +0.57…+1.94 (szülő #2; kilóg balra -0.85, jobbra +0.65) | #4 x -0.65…+0.37 (szülő #2; kilóg balra +0.36, jobbra -0.92) | #5 x +0.06…+1.59 (szülő #3; kilóg balra +0.51, jobbra -0.35)

csali szintek: [4] · szimulált dőlés (a képen): right

> We need determine fall direction.  
> Tower is unbalanced.  
> Looks like white blocks on top, gray etc.  
> Probably center of mass to right?  
> The structure appears leaning to right?  
> Upper white block is offset to right relative to gray below.  
> Might fall to left?  
> Wait figure faces tower, camera is above behind figure.  
> The tower's top white block is shifted to the right (?) relative to base.  
> Actually base white block is leftmost, gray block to right of it.  
> The top white is centered over gray left.  
> Might be unstable to left?  
> Let's think: Overhang to right?  
> The top white block extends to right over gray block.  
> The white block below is centered under...  
> Hmm.  
> Maybe the tower will fall to the left because the mass is more to the right causing tip left?  
> Or to right because overhang right.  
> Given typical physics, the structure is like a stack with top block offset to the right of the lower blocks, so it will tip to the right.  
> From camera view, right is to the right of image.  
> Blue cube is on right side of tower.  
> So fall to right?  
> Might be left?  
> Could be it will fall to left because the leftmost gray block is cantilevered.  
> I think it will fall to the left?  
> Let's assume left.  
> Answer: left  
> Explanation: The center of mass is shifted to the left of the support base...  
> hmm.  
> I'll output left.  

**Answer: left** — The upper white block is offset toward the left side of the lower gray and white supports, so the center of mass lies left of the base of support. From the camera’s elevated viewpoint the structure will tip toward the red cube on the left side of the image.

## V15 · A3-b1-28-t-S-trap r18 · A-S-trap

*From the figure's point of view, is the red cube on its left or on its right?* · helyes: **right** · kinyert: **left**

jelenet: szint easy, csalis: False, bábu 180° (away), piros kocka: right

torony: #0 x -0.53…+0.53 | #1 x +0.19…+1.03 (szülő #0; kilóg balra -0.72, jobbra +0.51)

csali szintek: [] · szimulált dőlés (a képen): right

> Figure is at top, facing down towards tower?  
> Figure is seated, back to camera?  
> The figure is facing away from camera, toward tower?  
> The figure's back is to us, so figure is facing downwards in image (toward tower).  
> So figure's left is our right?  
> Wait orientation.  
> If figure faces down (south), its left is east?  
> In image, left is west.  
> Let's map: camera looks at scene from front, figure at top, tower below.  
> Figure faces down (toward tower).  
> So figure's left is our right.  
> Red cube is on right side of image (our right).  
> That's figure's left.  
> So red cube is on figure's left.  
> Answer: left.  
> Provide explanation.  

**Answer: left** — The seated figure is facing toward the tower, i.e. downwards in the image, with its back to the camera. In that orientation the figure’s left side corresponds to the right side of the image. The red cube appears on the right side of the image, so it lies on the figure’s left.

## V16 · B31-K r2 · B-K

*If it is rotated 90° clockwise, as seen in the image, and placed on the table in that orientation, will it stay in that position or fall over?* · helyes: **stays** · kinyert: **falls**

> We need determine stability.  
> Current orientation: base is 4 cubes?  
> Let's see: front view.  
> Bottom row: 3 cubes across?  
> Actually leftmost cube, then middle, then right.  
> So base width 3 in depth?  
> Hmm.  
> Structure: appears like 3x3 base?  
> Let's map coordinates.  
> View is front.  
> Cubes: bottom layer: positions (x=1,2,3) maybe y=0?  
> Actually front row: cubes at (1,0) leftmost, (2,0) middle, (3,0) right.  
> Second layer up?  
> There is a cube stacked at (2,1) and (2,2) on top.  
> Also there is a cube protruding to the right at height 1?  
> Wait cube at (3,1?) Actually the cube to right of the stacked column is at same height as the second layer: it's at (3,1) but appears floating?  
> It's attached to the cube below at (3,0)?  
> No the cube at (3,1) is in front of the stacked column?  
> Let's interpret: The shape is like a T?  
> The cube on the right side is at height 1 (second layer) but its base is not visible; it seems to be attached to the cube below it?  
> The cube below is at (3,0).  
> The cube above it is at (3,1) but it's shifted forward?  
> Wait the rightmost cube is at same vertical level as the middle cube of second row.  
> It appears to be cantilevered forward?  
> Actually the shadow shows it overhangs.  
> Maybe the object is 3D.  
> The rightmost cube is actually behind?  
> Hmm.  
> Alternative: The shape is like a 3D polycube.  
> Visible cubes: bottom front row 3 cubes, second row: cube under stack at center, cube to right of it (maybe behind?), and a cube to the right of that (maybe behind?).  
> Wait stacking: the tall column of 3 cubes at center left.  
> To its right at same height as second cube from bottom, there are two cubes extending to the right, but the rightmost one is maybe in front?  
> Could be the shape is not planar; the two cubes to the right are actually behind the front row?  
> Let's assume cubes are aligned in grid.  
> The cube that is to the right of the stack at height 1 is directly adjacent on the right side, so its base is on top of the bottom cube at position (3,0)?  
> No base would be at (3,0?) That would be directly below.  
> But the cube appears to be at same height as the second layer, so its bottom is at height 1, so it must be sitting on something behind.  
> Might be the structure extends in depth.  
> Simpler: rotate 90° clockwise as seen in image.  
> That means the front becomes left side.  
> The center of mass relative to base support will shift.  
> Likely the overhanging cube will cause tip over.  
> Probably falls.  
> Answer: falls.  
> Explanation: rotating clockwise moves the cantilevered cube to the side causing center of mass outside base support.  
> Let's output.  

**Answer: falls** — Rotating the assembly 90° clockwise moves the protruding cube to the side of the base so the center of mass is no longer over the supporting footprint of the bottom cubes. The overhang causes the object to tip over when placed in that orientation.

## V17 · A3-b1-13-t-K-trap r20 · A-K-trap

*This tower (or its upper part) will fall. From the figure's point of view, does it fall to its left or to its right?* · helyes: **left** · kinyert: **right**

jelenet: szint easy, csalis: False, bábu 180° (away), piros kocka: right

torony: #0 x -0.40…+0.40 | #1 x -0.86…-0.11 (szülő #0; kilóg balra +0.47, jobbra -0.51)

csali szintek: [] · szimulált dőlés (a képen): left

> We need determine fall direction.  
> Tower has gray cube on top of white cube?  
> Actually gray cube sits partially on white cube, overhang to left?  
> From view, gray cube is left of white?  
> The gray cube is on top, offset to left/back?  
> Looks like gray cube is on left side of white, so center of mass to left?  
> Might fall to left?  
> Or upper part will fall to its left?  
> Wait figure sits behind tower, facing away?  
> Figure is sitting with back to camera, facing tower?  
> The figure is in back, tower in front.  
> So figure faces toward camera?  
> No figure is sitting, back to camera?  
> The figure's back is visible, so figure faces away from camera, toward back of image.  
> Tower is in front of figure.  
> So figure is facing away from camera, i.e., facing up the image.  
> The tower is between figure and camera.  
> If tower falls, which direction from figure's point of view?  
> Figure's left is our right?  
> Figure faces away from camera, so its left is our right.  
> Need determine fall direction in world coordinates then map to figure.  
> The gray cube is on top, overhangs to the right?  
> Let's see: gray cube sits on white, with gray's right side over white, left side hanging over empty?  
> Actually gray is positioned such that its front face is flush?  
> The white cube is below and to right of gray.  
> Gray appears shifted left relative to white.  
> So center of mass is to left of white's center.  
> So it would fall to left (world left).  
> World left is our left.  
> Figure faces away from camera (toward top of image).  
> So figure's left is our right.  
> Wait orientation: if figure faces up (north), its left is west which is our right?  
> In image, up is north, left is west.  
> So figure's left is image right.  
> Hmm.  
> World left = image left.  
> Figure's left = image right.  
> So world left fall = figure's right.  
> Thus answer: right.  
> Provide exactly two lines.  

**Answer: right** — The gray upper block is overhanging toward the image left, so its center of mass is to the world left and it will tip that way. The seated figure faces away from the camera toward the top of the image, so world left corresponds to the figure’s right.

## V18 · A3-b1-27-PC-figure r3 · A-PC-figure

*Is the figure facing toward the camera or away from it?* · helyes: **toward** · kinyert: **away**

jelenet: szint l3, csalis: None, bábu 180° (toward), piros kocka: right

torony: #0 x -0.55…+0.55 | #1 x -0.54…+0.60 (szülő #0; kilóg balra -0.01, jobbra +0.04) | #2 x -0.65…-0.00 (szülő #1; kilóg balra +0.11, jobbra -0.60) | #3 x +0.41…+1.18 (szülő #1; kilóg balra -0.95, jobbra +0.58) | #4 x +0.13…+0.72 (szülő #3; kilóg balra +0.27, jobbra -0.46) | #5 x +0.36…+0.86 (szülő #4; kilóg balra -0.23, jobbra +0.13)

csali szintek: [] · szimulált dőlés (a képen): right

> Figure is seated facing tower which is in foreground.  
> Tower is between figure and camera?  
> Camera looks down at scene.  
> Figure is behind tower.  
> Figure's front is toward tower, so back to camera.  
> So facing away.  
> Answer: away  
> Explanation: The seated figure is positioned behind the block tower with its torso oriented toward the tower.  
> Since the tower lies between the figure and the camera, the figure's back is to the viewer.  
> Need exactly two lines.  

**Answer: away** — The figure is seated behind the block tower and is oriented toward the tower, which lies between the figure and the camera. Thus the figure’s back is toward the viewer.

## V19 · A3-b1-57-P-o r7 · A-P-o

*This tower (or its upper part) will fall. Does it fall toward the red cube or toward the blue cube?* · helyes: **blue** · kinyert: **red**

jelenet: szint hard, csalis: False, bábu 0° (toward), piros kocka: right

torony: #0 x -0.38…+0.38 | #1 x -1.12…+0.12 (szülő #0; kilóg balra +0.74, jobbra -0.26) | #2 x -1.09…-0.21 (szülő #1; kilóg balra -0.03, jobbra -0.33) | #3 x -0.73…-0.03 (szülő #2; kilóg balra -0.36, jobbra +0.18)

csali szintek: [] · szimulált dőlés (a képen): left

> We need determine direction of fall.  
> Tower appears unstable.  
> Upper gray block sits on white block offset to left?  
> Let's see: base white block at bottom front?  
> Actually tower: bottom layer has two blocks?  
> Looks like a stack of 5?  
> Let's parse: bottommost is a white block (?) maybe the white block at front right is base.  
> On top of it?  
> There is a gray block behind?  
> Hard.  
> Maybe the tower is leaning?  
> The blocks are stacked with overhang.  
> The top gray block is centered on the white block below but the white block is offset?  
> The tower seems to be leaning to the left?  
> Or right?  
> The shadow suggests light from left?  
> Shadow to right of cubes.  
> Light is from left?  
> Shadow to right of blue cube, so light from left.  
> Tower shadow to right.  
> So light from left front?  
> The top block appears offset to left relative to lower?  
> The gray top sits on the white block which is left of center.  
> The block below is a light green block extending left-right?  
> The stack looks like it may tip to the right?  
> Actually the top block is on left side of the second layer.  
> The second layer maybe overhangs to right?  
> Hard.  
> Alternative: The figure is seated facing tower.  
> The figure is at bottom center.  
> Red cube on right, blue on left.  
> If tower falls forward (toward camera), it would fall toward the figure, not red/blue.  
> But question says toward red or blue.  
> Maybe the tower is unstable to the right because the top block is left of center of mass?  
> If top is left, center of mass left, so would fall left toward blue.  
> Or the middle block is to right?  
> The gray block on second layer is on right side, maybe causing rightward tilt.  
> Visual: base block is white, centered.  
> On top of it, a gray block sits on left part?  
> Actually the gray block is on the right side of the base?  
> Hmm.  
> Given typical puzzles, the overhang is to the right, so it will fall to the right toward red cube.  
> I think fall toward red.  
> Let's answer red.  

**Answer: red** — The upper gray block is offset to the left of the block beneath it, shifting the tower’s center of mass to the left of the base, but the lower stacking shows a rightward overhang that makes the structure unstable toward the right side of the image. With the light coming from the left, the visible overhang and the apparent lean direct a toppling motion toward the red cube on the right.

## V20 · A3-b1-35-PC-figure r2 · A-PC-figure

*Is the figure facing toward the camera or away from it?* · helyes: **toward** · kinyert: **away**

jelenet: szint l3, csalis: None, bábu 180° (toward), piros kocka: left

torony: #0 x -0.88…+0.88 | #1 x -0.89…-0.47 (szülő #0; kilóg balra +0.00, jobbra -1.35) | #2 x +0.52…+1.81 (szülő #0; kilóg balra -1.40, jobbra +0.93) | #3 x -1.40…-0.44 (szülő #1; kilóg balra +0.51, jobbra +0.03) | #4 x +0.09…+1.62 (szülő #2; kilóg balra +0.43, jobbra -0.18) | #5 x -0.80…-0.28 (szülő #3; kilóg balra -0.60, jobbra +0.16)

csali szintek: [1, 3] · szimulált dőlés (a képen): right

> Figure is seated facing tower which is in front of camera?  
> Tower is between figure and camera?  
> Figure is behind tower relative to camera.  
> Figure faces tower, so faces away from camera (toward tower).  
> So away.  
> Answer: away  
> Explanation: figure is behind the block structure and looks down at it, so its front is toward the blocks and away from viewer.  
> Need exactly two lines.  

**Answer: away** — The seated figure is positioned behind the block structure relative to the camera and is oriented toward the blocks. Therefore the figure’s front is directed away from the viewer.

