#!/bin/bash
set -euo pipefail

cd /app/nethack

python3 - <<'PY'
from pathlib import Path

def replace_once(path: Path, unfinished: str, implementation: str) -> None:
    source = path.read_text()
    if unfinished not in source:
        raise SystemExit(f"unfinished passage helper not found in {path}")
    path.write_text(source.replace(unfinished, implementation, 1))


hack = Path("src/hack.c")
replace_once(
    hack,
    """{
    (void) x;
    (void) y;
    return FALSE;
}""",
    """{
    struct rm *lev = &levl[x][y];

    return (boolean) !((IS_STWALL(lev->typ) || IS_TREE(lev->typ))
                       && (lev->wall_info & W_NONDIGGABLE));
}""",
)
replace_once(
    hack,
    """{
    (void) x;
    (void) y;
    return FALSE;
}""",
    """{
    return (boolean) !(IS_STWALL(levl[x][y].typ)
                       && (levl[x][y].wall_info & W_NONPASSWALL));
}""",
)
replace_once(
    hack,
    """{
    (void) mdat;
    (void) x;
    (void) y;
    return FALSE;
}""",
    """{
    return (boolean) ((Sokoban && sobj_at(BOULDER, x, y))
                      || (IS_OBSTRUCTED(levl[x][y].typ)
                          && (!tunnels(mdat) || needspick(mdat)
                              || !may_dig(x, y))
                          && !(passes_walls(mdat) && may_passwall(x, y))));
}""",
)
replace_once(
    hack,
    """{
    (void) mon;
    return 0;
}""",
    """{
    int amt;
    struct permonst *ptr = mon->data;

    if ((mon == &gy.youmonst) ? Passes_walls : passes_walls(ptr))
        return 0;
    if (bigmonst(ptr)
        && !(amorphous(ptr) || is_whirly(ptr) || noncorporeal(ptr)
             || slithy(ptr) || can_fog(mon)))
        return 1;
    amt = (mon == &gy.youmonst) ? inv_weight() + weight_cap()
                               : curr_mon_load(mon);
    if (amt > WT_TOOMUCH_DIAGONAL)
        return 2;
    if (mon == &gy.youmonst && Sokoban)
        return 3;
    return 0;
}""",
)
replace_once(
    hack,
    """{
    (void) mdat;
    (void) flank1x;
    (void) flank1y;
    (void) flank2x;
    (void) flank2y;
    return FALSE;
}""",
    """{
    return (boolean) (bad_rock(mdat, flank1x, flank1y)
                      && bad_rock(mdat, flank2x, flank2y));
}""",
)

mon = Path("src/mon.c")
replace_once(
    mon,
    """{
    (void) mon;
    (void) terrain;
    return FALSE;
}""",
    """{
    if (IS_TREE(terrain))
        return (boolean) (m_carrying(mon, AXE)
                          || (m_carrying(mon, BATTLE_AXE)
                              && !which_armor(mon, W_ARMS)));
    return (boolean) (m_carrying(mon, PICK_AXE)
                      || (m_carrying(mon, DWARVISH_MATTOCK)
                          && !which_armor(mon, W_ARMS)));
}""",
)
replace_once(
    mon,
    """{
    (void) flag;
    (void) x;
    (void) y;
    (void) rockok;
    (void) treeok;
    return FALSE;
}""",
    """{
    int terrain = levl[x][y].typ;
    boolean toolok = IS_TREE(terrain) ? treeok : rockok;

    return (boolean) (((flag & ALLOW_WALL) && may_passwall(x, y))
                      || (toolok && may_dig(x, y)));
}""",
)
PY

make all
