"""Common sites of Rule 90 rows, with a single live cell at the origin initially."""
from collections import deque
from math import comb


def gray(x):
    """Use sign-extended digits. The sign bits cancel, even for negative x."""
    return x ^ (x << 1)


def decode(y):
    """Prefix XOR from the least significant digit. A final odd parity gives a negative site."""
    if y < 0:
        raise ValueError("negative code")
    x = 0
    while y:
        x ^= -(y & -y)
        y &= y - 1
    return x


def cube(times):
    """The common codes are fixed | s, with s ranging through submasks of free."""
    ones = zeros = 0
    free = -1
    for n in times:
        if type(n) is not int or n < 0:
            raise ValueError("times must be nonnegative integers")
        variable = n << 1
        ones |= n & ~variable
        zeros |= ~(n | variable)
        free &= variable
    if free < 0:
        raise ValueError("empty family")
    return None if ones & zeros else (ones, free)


def size(times):
    model = cube(times)
    return 0 if model is None else 1 << model[1].bit_count()


def sites(times):
    model = cube(times)
    if model is not None:
        fixed, mask = model
        subset = mask
        while True:
            yield decode(fixed | subset)
            if subset == 0:
                return
            subset = (subset - 1) & mask


def carry_edges(m, c):
    """Allowed (next carry, lost bit, digit of n) transitions."""
    for digit in (0, 1):
        if digit == 0 and c % 4 == 2:
            continue
        yield (c + m * digit) // 2, digit * (c & 1), digit


def spectrum(m):
    """Least loss in each residue class, with a witness time or None if unreachable.

    For a non-Mersenne odd m, each finite entry (loss,n) represents the progression
    loss + h*N. Entries are found by zero-one BFS over (carry, residue).
    """
    if type(m) is not int or m < 1 or m % 2 == 0 or m & (m + 1) == 0:
        raise ValueError("expected an odd, positive, non-Mersenne multiplier")
    h = m.bit_length() - m.bit_count()
    start = (0, 0)
    cost = {start: 0}
    back = {}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        carry, r = node
        for child, loss, digit in carry_edges(m, carry):
            other = (child, (r + loss) % h)
            total = cost[node] + loss
            if other not in cost or total < cost[other]:
                cost[other] = total
                back[other] = node, digit
                if loss:
                    queue.append(other)
                else:
                    queue.appendleft(other)
    answer = []
    for r in range(h):
        node = (0, r)
        if node not in cost:
            answer.append(None)
            continue
        n = 0
        while node != start:
            node, digit = back[node]
            n = 2 * n + digit
        if n == 0:
            # Replace the empty walk by a positive time with full overlap.
            n = full_time(m)
        answer.append((cost[0, r], n))
    return answer


def full_time(m):
    """A positive n such that mn consists entirely of ones."""
    if m < 1 or m % 2 == 0:
        raise ValueError("expected positive odd m")
    ones = 1
    while ones % m:
        ones = 2 * ones + 1
    return ones // m


def prefix_witness(m):
    """Construct loss equal to the number of zeros in m."""
    if m < 1 or m % 2 == 0 or m & (m + 1) == 0:
        raise ValueError("expected an odd, positive, non-Mersenne multiplier")
    order = (m * full_time(m)).bit_length()
    p = (1 << m.bit_length()) - 1
    while s := p % m:
        v = (s & -s).bit_length() - 1
        p = (p << (order - v)) - 1
    return p // m


def transfer(k, weight):
    """Transfer by number of ones in the last column of k ordered times."""
    if k < 1:
        raise ValueError("expected at least one row")
    matrix = []
    for i in range(k + 1):
        row = []
        for j in range(k + 1):
            count = comb(i, j)
            if i < k and j >= k - i:
                count += comb(i, j - (k - i))
            row.append(count * (weight if j == k else 1))
        matrix.append(row)
    return matrix
