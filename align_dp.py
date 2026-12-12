import math

P_SPLIT = 1.5
P_MERGE = 1.5
P_GAP = 5.0
MU = math.log(1.05)


def length_cost(a, b):
    r = math.log((b + 10) / (a + 10)) - MU
    return 4.0 * r * r


def align_names(no_names, en_names, no_len, en_len):
    n, m = len(no_names), len(en_names)
    inf = float("inf")
    cost = [[inf] * (m + 1) for _ in range(n + 1)]
    back = [[None] * (m + 1) for _ in range(n + 1)]
    cost[0][0] = 0.0
    pre_no = [0]
    for x in no_len:
        pre_no.append(pre_no[-1] + x)
    pre_en = [0]
    for x in en_len:
        pre_en.append(pre_en[-1] + x)

    def relax(i, k, c, prev, op):
        if c < cost[i][k] - 1e-9:
            cost[i][k] = c
            back[i][k] = (prev, op)

    for i in range(n + 1):
        for k in range(m + 1):
            here = cost[i][k]
            if here == inf:
                continue
            if i < n and k < m and no_names[i] == en_names[k]:
                relax(i + 1, k + 1, here + length_cost(no_len[i], en_len[k]), (i, k), (1, 1))
            if i < n and k + 1 < m and no_names[i] == en_names[k] == en_names[k + 1]:
                c = here + length_cost(no_len[i], en_len[k] + en_len[k + 1]) + P_SPLIT
                relax(i + 1, k + 2, c, (i, k), (1, 2))
            if k < m:
                for g in (2, 3, 4):
                    if i + g <= n and all(no_names[i + j] == en_names[k] for j in range(g)):
                        a = pre_no[i + g] - pre_no[i]
                        c = here + length_cost(a, en_len[k]) + P_MERGE * (g - 1)
                        relax(i + g, k + 1, c, (i, k), (g, 1))
            if i < n:
                relax(i + 1, k, here + P_GAP, (i, k), (1, 0))
            if k < m:
                relax(i, k + 1, here + P_GAP, (i, k), (0, 1))

    ops = []
    i, k = n, m
    while (i, k) != (0, 0):
        prev, op = back[i][k]
        ops.append((prev, op))
        i, k = prev
    ops.reverse()
    pairs = []
    for (i, k), (a, b) in ops:
        pairs.append((list(range(i, i + a)), list(range(k, k + b))))
    return pairs, cost[n][m]
