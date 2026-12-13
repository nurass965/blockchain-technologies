# This file contains a borrowed line: rotr_borrowed (see README)
def rotr_borrowed(x, n):
    return ((x >> n) | (x << (32 - n))) & 0xffffffff  # borrowed