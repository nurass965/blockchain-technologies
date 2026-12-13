# This file contains a borrowed line: rotr_borrowed (see README)
def rotr_borrowed(x, n):
    return ((x >> n) | (x << (32 - n))) & 0xffffffff  # borrowed
def ch(e, f, g):
    return ((e & f) ^ (~e & g)) & 0xffffffff


def maj(a, b, c):
    return (a & b) ^ (a & c) ^ (b & c)
def big_sigma0(x):
    return rotr_borrowed(x, 2) ^ rotr_borrowed(x, 13) ^ rotr_borrowed(x, 22)


def big_sigma1(x):
    return rotr_borrowed(x, 6) ^ rotr_borrowed(x, 11) ^ rotr_borrowed(x, 25)


def small_sigma0(x):
    return rotr_borrowed(x, 7) ^ rotr_borrowed(x, 18) ^ (x >> 3)


def small_sigma1(x):
    return rotr_borrowed(x, 17) ^ rotr_borrowed(x, 19) ^ (x >> 10)