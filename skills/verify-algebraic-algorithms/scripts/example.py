"""Count bilinear products in a recursive convolution and test a degeneration."""

from fractions import Fraction
import json


def split_product(left, right):
    size = len(left)
    if size == 1:
        return [left[0] * right[0]], 1
    half = size // 2
    a, b = left[:half], left[half:]
    c, d = right[:half], right[half:]
    low, p = split_product(a, c)
    high, q = split_product(b, d)
    sums, r = split_product([i + j for i, j in zip(a, b)],
                            [i + j for i, j in zip(c, d)])
    result = [0] * (2 * size - 1)
    for i, (u, v, w) in enumerate(zip(low, high, sums)):
        result[i] += u
        result[i + half] += w - u - v
        result[i + size] += v
    return result, p + q + r


def convolution(left, right):
    if not left or not right:
        raise ValueError("supply two nonempty coefficient arrays")
    size = 1 << (max(len(left), len(right)) - 1).bit_length()
    values, products = split_product([*left, *([0] * (size - len(left)))],
                                     [*right, *([0] * (size - len(right)))])
    return dict(coefficients=values[:len(left) + len(right) - 1],
                products=products, padded=size)


def divided_difference(left, right, t):
    if not t:
        raise ValueError("singular evaluation at zero, extract the coefficient instead")
    (a, b), (c, d) = left, right
    return Fraction((a + t*b) * (c + t*d) - a*c, t)


def example():
    x = (0, 1)
    plus = divided_difference(x, x, 1)
    minus = divided_difference(x, x, -1)
    return dict(full=convolution([1, 2, 3], [4, 5, 6]), at_one=str(plus),
                at_minus_one=str(minus), recovered=str((plus + minus) / 2))


if __name__ == "__main__":
    print(json.dumps(example(), sort_keys=True))
