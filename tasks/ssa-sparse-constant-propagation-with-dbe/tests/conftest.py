
h1_input_ir = """\
func cascade():
block entry:
    a = const_int 1
    b = add a, 2
    c = add b, b
    d = cmp_lt c, 10
    br_cond d, S, B

block S:
    x = const_int 100
    br M

block B:
    y = const_int 200
    br M

block M:
    r = phi S: x, B: y
    ret r
"""

h2_input_ir = """\
func undef_arg(z):
block entry:
    a = add z, 1
    br_cond a, L1, L2

block L1:
    t = const_int 1
    br M

block L2:
    f = const_int 2
    br M

block M:
    m = phi L1: t, L2: f
    ret m
"""

h3_input_ir = """\
func multipred(k):
block entry:
    zero = const_int 0
    br_cond zero, A, B

block A:
    va = const_int 10
    br M

block B:
    vb = const_int 20
    br M

block C:
    vc = const_int 30
    br M

block M:
    r = phi A: va, B: vb, C: vc
    ret r
"""

h4_input_ir = """\
func phichain(flag):
block entry:
    br_cond flag, L1, L2

block L1:
    a = const_int 1
    br M

block L2:
    a2 = const_int 2
    br M

block M:
    p = phi L1: a, L2: a2
    q = phi L1: p, L2: p
    ret q
"""

h5_input_ir = """\
func phione():
block entry:
    one = const_int 1
    br_cond one, T, F

block T:
    vt = const_int 3
    br M

block F:
    vf = const_int 3
    br M

block M:
    r = phi T: vt, F: vf
    ret r
"""

h6_input_ir = """\
func nested(flag):
block entry:
    a = const_int 2
    b = const_int 3
    s = add a, b
    br_cond flag, X, Y

block X:
    x1 = add s, 5
    br Z

block Y:
    y1 = add s, 6
    br Z

block Z:
    r = phi X: x1, Y: y1
    ret r
"""

h7_input_ir = """\
func dbl(flag):
block entry:
    br_cond flag, A, B

block A:
    a = const_int 10
    br C

block B:
    b = const_int 20
    br C

block C:
    v = phi A: a, B: b
    k = const_int 1
    br_cond k, D, E

block D:
    d = add v, 1
    br F

block E:
    e = const_int 999
    br F

block F:
    out = phi D: d, E: e
    ret out
"""

h8_input_ir = """\
func three(flag):
block entry:
    br_cond flag, A, B

block A:
    va = const_int 1
    br M

block B:
    vb = const_int 1
    br M

block C:
    vc = const_int 999
    br M

block M:
    r = phi A: va, B: vb, C: vc
    ret r
"""

h9_input_ir = """\
func undefcase(y):
block entry:
    a = add y, 0
    br_cond y, T, F

block T:
    t = add a, 1
    br M

block F:
    f = add a, 2
    br M

block M:
    r = phi T: t, F: f
    ret r
"""

h10_input_ir = """\
func divzero():
block entry:
    a = const_int 10
    z = const_int 0
    q = div a, z
    br_cond q, T, F

block T:
    t = const_int 1
    br M

block F:
    f = const_int 2
    br M

block M:
    r = phi T: t, F: f
    ret r
"""

h11_input_ir = """\
func chain():
block entry:
    zero = const_int 0
    br_cond zero, A, B

block A:
    a1 = const_int 1
    br X

block X:
    ax = const_int 2
    br Y

block Y:
    ay = const_int 3
    br Z

block Z:
    az = const_int 4
    br M

block B:
    b1 = const_int 5
    br M

block M:
    r = phi A: a1, B: b1
    ret r
"""

h12_input_ir = """\
func nestedphi(flag):
block entry:
    a = const_int 7
    br_cond flag, L1, L2

block L1:
    x = add a, 1
    br M

block L2:
    y = add a, 2
    br M

block M:
    p = phi L1: x, L2: y
    q = add p, 3
    ret q
"""

h13_input_ir = """\
func late():
block entry:
    x = const_int 1
    y = add x, 1
    br A

block A:
    z = add y, 1
    br B

block B:
    w = add z, 1
    ret w
"""

h14_input_ir = """\
func mixed(v):
block entry:
    a = add v, 1
    b = add a, 2
    c = add b, 3
    d = add c, 4
    br_cond v, T, F

block T:
    t = const_int 10
    br M

block F:
    f = const_int 20
    br M

block M:
    r = phi T: t, F: f
    ret r
"""

h15_input_ir = """\
func complex():
block entry:
    x = const_int 1
    y = add x, 2
    z = add y, 3
    k = cmp_lt z, 10
    br_cond k, A, B

block A:
    a1 = add z, 1
    a2 = add a1, 1
    br M

block B:
    b1 = const_int 99
    br M

block M:
    r = phi A: a2, B: b1
    ret r
"""