"""A castle on an island in 75 edits, as an agent would write them: `live.py steps castle` draws a picture after each."""

BRICKS = "70%stone_bricks,14%cracked_stone_bricks,16%mossy_stone_bricks"
ROOF = "70%deepslate_tiles,30%deepslate_bricks"
STEPS = []


def s(*lines):
    STEPS.append("\n".join(lines))


s("fill 0..111,0,0..111 sand")
s("fill 0..111,1..4,0..111 water")
s("cyl 56,1,56 50 4 sand")
s("cyl 56,1,56 47 5 stone")
s("cyl 56,6,56 46 1 grass_block")
s("dome 24,6,30 13 grass_block")
s("dome 32,6,20 10 grass_block")
s(f"walls 36..76,7..14,36..76 {BRICKS}")
s(f"walls 37..75,7..13,37..75 {BRICKS}")
for a,b in (("36,15,36","2,0,0"),("36,15,76","2,0,0"),("36,15,36","0,0,2"),("76,15,36","0,0,2")): s(f"fill {a} stone_bricks",f"stack {a} 20 {b}")
s(f"cyl 36,6,36 5 16 {BRICKS}")
s("cyl 36,22,36 6 1 polished_andesite")
s(f"cone 36,23,36 7 11 {ROOF}")
s("fill 41,17..18,36;36,17..18,41;31,17..18,36;36,17..18,31 yellow_stained_glass","fill 36,17..18,36 glowstone","clear 37..40,17..18,36;32..35,17..18,36;36,17..18,37..40;36,17..18,32..35")
for x,z in ((69,29),(29,69),(69,69)): s(f"copy 29..43,16..34,29..43 {x},16,{z}",f"cyl {x+7},6,{z+7} 5 10 {BRICKS}")
s(f"fill 50..62,7..19,73..79 {BRICKS}")
s("clear 53..59,7..12,73..79","clear 54..58,13,73..79")
s("fill 53..59,12,76;54..58,13,76 iron_bars")
s("roof 49..63,20,72..80 dark_oak_stairs x ends=stripped_dark_oak_log inset=1")
s("fill 52,15..16,79;56,15..17,79;60,15..16,79 yellow_stained_glass","fill 52,15..16,78;56,15..17,78;60,15..16,78 glowstone")
s("fill 53..59,6,72..102 dirt_path")
s("fill 53..59,6,98..111 spruce_planks")
s("fill 53,7,98..111;59,7,98..111 spruce_fence")
s("fill 53,8,98;59,8,98;53,8,104;59,8,104;53,8,110;59,8,110 lantern")
s("fill 54..58,6,62..75 gravel")
s("fill 45..67,7..25,43..61 smooth_stone")
s(f"walls 45..67,7..25,43..61 {BRICKS}")
s("walls 45..67,16,43..61 polished_andesite")
s("fill 45,7..25,43;67,7..25,43;45,7..25,61;67,7..25,61 dark_oak_log")
s("fill 48..49,10..13,61;52..53,10..13,61;59..60,10..13,61;63..64,10..13,61 yellow_stained_glass","fill 48..49,10..13,60;52..53,10..13,60;59..60,10..13,60;63..64,10..13,60 glowstone")
s("copy 46..66,10..13,60..61 46,19,60")
s("fill 67,10..13,47..48;67,10..13,51..52;67,10..13,55..56 yellow_stained_glass","fill 66,10..13,47..48;66,10..13,51..52;66,10..13,55..56 glowstone")
s("copy 66..67,10..13,46..57 66,19,46")
s("clear 55..57,7..10,61","fill 55,7,61 dark_oak_door[south]","fill 56,7..9,61 stone_bricks","fill 57,7,61 dark_oak_door[south]")
s("roof 44..68,26,42..62 dark_oak_stairs hip")
s(f"cyl 56,24,52 6 22 {BRICKS}")
s("cyl 56,46,52 7 1 polished_andesite")
s(f"cone 56,47,52 8 16 {ROOF}")
s("line 56,63,52 56,67,52 dark_oak_fence")
s("fill 56,40..43,58;62,40..43,52;50,40..43,52;56,40..43,46 yellow_stained_glass","fill 56,40..43,57;61,40..43,52;51,40..43,52;56,40..43,47 glowstone")
s("fill 57..59,62..65,52 red_wool","fill 60,63..65,52 red_wool")
# A house, and copies of it.
s("fill 84..91,7,50..56 cobblestone")
s("walls 84..91,8..11,50..56 white_terracotta")
s("fill 84,7..11,50;91,7..11,50;84,7..11,56;91,7..11,56 oak_log")
s("fill 86,9..10,56;89,9..10,56;91,9..10,52;91,9..10,54;84,9..10,53 yellow_stained_glass","fill 86,9..10,55;89,9..10,55;90,9..10,52;90,9..10,54;85,9..10,53 glowstone","fill 87..88,8,56 oak_door[south]")
s("roof 83..92,12,49..57 brick_stairs x ends=white_terracotta inset=1")
s("copy 83..92,7..17,49..57 82,7,62 rot90")
s("copy 83..92,7..17,49..57 66,7,86")
s("copy 83..92,7..17,49..57 38,7,85 rot90")
s("copy 83..92,7..17,49..57 82,7,34")
s("copy 83..92,7..17,49..57 18,7,50 flipx")
s("copy 83..92,7..17,49..57 20,7,66 rot90")
# A tree, and more.
s("fill 48,7..11,92 oak_log","ball 48,13,92 3 oak_leaves[persistent=true]","fill 48,10..12,92 oak_log")
for x,z in ((65,82),(77,95),(94,58),(92,43),(66,16),(52,12),(78,20),(12,58),(26,82),(41,97),(20,40),(84,78),(44,22)): s(f"copy 45..51,7..16,89..95 {x-3},7,{z-3}")
s("fill 51,7,74..96;61,7,81..96 oak_fence")
s("fill 51,8,82;61,8,82;51,8,89;61,8,89;51,8,96;61,8,96 lantern")
s("fill 70..76,7,96 poppy","fill 40..46,7,99 dandelion","fill 63..65,7,94..97 60%poppy,40%dandelion")
s("fill 20..22,4..5,92..98 spruce_planks","fill 20,6,98;22,6,98 lantern")

SHOTS = {"hero": ["--from", "132,58,124", "--to", "56,17,58"]}
