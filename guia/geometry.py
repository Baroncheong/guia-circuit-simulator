"""Track geometry: smooth closed lines, curvature, and the line of least curvature."""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import lsq_linear
from scipy.sparse import coo_matrix, diags, vstack


def arc(xy):
    return np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]


def closed_line(xy, ds=4.0, smooth=6.0):
    """Resample a closed line at about `ds` metres and low-pass it over `smooth` metres.

    Returns points (n, 2), curvature (1/m, positive = left) and total length.
    Filtering in Fourier space keeps the line perfectly periodic.
    """
    xy = np.asarray(xy, float)
    if np.hypot(*(xy[0] - xy[-1])) < 0.5:
        xy = xy[:-1]
    p = np.vstack([xy, xy[:1]])
    s = arc(p)
    # linear first, so that kinks between road segments do not overshoot
    fine = np.linspace(0, s[-1], int(s[-1]), endpoint=False)
    p = np.c_[np.interp(fine, s, p[:, 0]), np.interp(fine, s, p[:, 1])]
    p = np.vstack([p, p[:1]])
    s = arc(p)
    n = int(round(s[-1] / ds))
    q = CubicSpline(s, p, bc_type="periodic")(np.linspace(0, s[-1], n, endpoint=False))
    z = q @ [1, 1j]
    k = 2 * np.pi * np.fft.fftfreq(n, s[-1] / n)
    Z = np.fft.fft(z) * np.exp(-0.5 * (k * smooth) ** 2)
    z, d1, d2 = np.fft.ifft(Z), np.fft.ifft(1j * k * Z), np.fft.ifft(-(k**2) * Z)
    kappa = (d1.real * d2.imag - d1.imag * d2.real) / np.abs(d1) ** 3
    return np.c_[z.real, z.imag], kappa, np.abs(d1).sum() * s[-1] / n


def normals(p):
    d = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    d /= np.hypot(*d.T)[:, None]
    return np.c_[-d[:, 1], d[:, 0]]


def least_curvature(centre, room, rounds=4):
    """Shift each centre-line point sideways by at most `room` metres to minimise total curvature squared."""
    n = len(centre)
    ref, offset, nor = centre, np.zeros(n), normals(centre)
    i = np.arange(n)
    second = coo_matrix((np.r_[np.ones(n), -2 * np.ones(n), np.ones(n)],
                         (np.r_[i, i, i], np.r_[(i - 1) % n, i, (i + 1) % n])), (n, n)).tocsr()
    for _ in range(rounds):
        # project the second difference on the current normal, so spacing along the line does not count
        cur = normals(ref)
        A = diags(cur[:, 0]) @ second @ diags(nor[:, 0]) + diags(cur[:, 1]) @ second @ diags(nor[:, 1])
        b = -np.sum(cur * (second @ centre), axis=1)
        A = vstack([A, 1e-4 * diags(np.ones(n))])
        offset = lsq_linear(A, np.r_[b, np.zeros(n)], (-room, room), lsmr_tol="auto", max_iter=60).x
        ref = centre + offset[:, None] * nor
    return ref, offset
