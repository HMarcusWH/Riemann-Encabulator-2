"""Rational endpoint arithmetic used by independent replayers."""
from fractions import Fraction as Q
from math import ceil


def pt(x):
    return Q(x),Q(x)


def sym(x):
    return -x,x


def add(*xs):
    return tuple(map(sum, zip(*xs)))


def sub(x,y):
    return x[0]-y[1],x[1]-y[0]


def scale(x,c):
    return tuple(sorted([r*c for r in x]))


def mul(x,y):
    terms = [a*b for a in x for b in y]
    return min(terms),max(terms)


def enc(a,l):
    return str(a[0]) if a[0]==a[1] else l.dyadic(*a,96)


def hi(x):
    return Q(ceil(x*2**96),2**96)


def parse(v,l):
    return l.pair(v) if type(v) is list else pt(l.q(v))
