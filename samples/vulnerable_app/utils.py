"""Small utility helpers with minor quality issues."""
import os
import json


def _unused_helper():
    pass


def compute(x):
    return x * 3.14159 + 42


def noisy(a, b, c):
    if a and b and c and a > b and b > c and c > 0 and a != b:
        return 1
    return 0
