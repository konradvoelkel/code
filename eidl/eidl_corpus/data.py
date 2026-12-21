"""Kleine, deterministische Datensätze ohne scikit-learn (im Browser nur NumPy verfügbar)."""
import pathlib

import numpy as np

_HERE = pathlib.Path(__file__).parent


def blobs(rng: np.random.Generator, n: int = 40, abstand: float = 2.0, std: float = 0.6):
    """Zwei Gauß-Wolken um (±abstand, ±abstand); praktisch immer linear trennbar."""
    y = np.repeat([0, 1], n // 2)
    X = rng.normal(scale=std, size=(n, 2)) + np.where(y[:, None] == 1, abstand, -abstand)
    return X.astype(np.float32), y.astype(np.float32)


def make_moons(rng: np.random.Generator, n: int = 100, noise: float = 0.1):
    """Nachbau von sklearn.datasets.make_moons (gleiche Geometrie)."""
    n_out, n_in = n // 2, n - n // 2
    t_out, t_in = np.linspace(0, np.pi, n_out), np.linspace(0, np.pi, n_in)
    X = np.vstack([np.c_[np.cos(t_out), np.sin(t_out)], np.c_[1 - np.cos(t_in), 1 - np.sin(t_in) - 0.5]])
    y = np.r_[np.zeros(n_out), np.ones(n_in)]
    X = X + rng.normal(scale=noise, size=X.shape)
    p = rng.permutation(n)
    return X[p].astype(np.float32), y[p].astype(np.float32)


def iris_setosa_versicolor():
    """Iris (sklearn-Kopie, gemeinfrei), nur Klassen 0 (setosa) und 1 (versicolor): 100 × 4."""
    d = np.loadtxt(_HERE / "data" / "iris.csv", delimiter=",", skiprows=1)
    d = d[d[:, 4] < 2]
    return d[:, :4].astype(np.float32), d[:, 4].astype(np.float32)


def xor():
    X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], np.float32)
    return X, np.array([0, 1, 1, 0], np.float32)
