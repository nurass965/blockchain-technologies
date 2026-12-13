# This file contains a borrowed line: rotr_borrowed (see README)
def rotr_borrowed(x, n):
    return ((x >> n) | (x << (32 - n))) & 0xffffffff  # borrowed
def ch(e, f, g):
    return ((e & f) ^ (~e & g)) & 0xffffffff


def maj(a, b, c):
    return (a & b) ^ (a & c) ^ (b & c)