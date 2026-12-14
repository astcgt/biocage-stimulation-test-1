"""Required friction coefficient on curved contact faces (biocage-evo/methods/e03_mu_req.py: face_mu -> mu_limit).

Fixed error behind these properties (FE-737; biocage-evo docs/DECISIONS.md, red-team round 2, git E c7f2e3e):
  the friction-limit method e02 assumed flat contact faces (one normal, friction in the X-Y plane); on the curved endplate faces this
  under-estimates mu_req by up to 7.5x. e03 keeps the normal of every face element and lets friction act in that element's own tangent
  plane. Its built-in self-test checks three fixed analytic cases; the property below checks the analytic value for generated faces:
    - a flat face of ANY orientation (tilt, azimuth, spin) under a uniform traction: mu = tangential / normal traction;
    - a cylinder patch of any radius and opening angle, pressed by a uniform pressure and sheared along its axis: mu = shear / pressure,
      whatever the curvature (every element's tangent plane contains the axis).
  The friction circle is replaced by an inscribed 16-gon in the linear programme, so the computed value lies in [mu, mu / cos(pi/16)].
The buggy twin is the production function fed with the flat-face assumption (every element normal = global z).
"""
import os
import numpy as np
import pytest
from hypothesis import given, settings, strategies as st
from _harness import E, load_module, assert_catches

e03 = load_module(os.path.join(E, 'methods', 'e03_mu_req.py'), extra_sys_path=(os.path.join(E, 'common'),))
POLY = 1.0 / np.cos(np.pi / e03.M_POLY)                      # inscribed polygon: conservative by at most this factor


def rot(tilt, azim, spin):
    cz, sz = np.cos(spin), np.sin(spin); S = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1.0]])
    ct, st_ = np.cos(tilt), np.sin(tilt); T = np.array([[ct, 0, st_], [0, 1, 0], [-st_, 0, ct]])
    ca, sa = np.cos(azim), np.sin(azim); A = np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1.0]])
    return A @ T @ S


def flat_face(tilt, azim, spin, p, ratio, alpha, n_grid=15):
    """Disc of radius 1 on a plane of any orientation; traction = -p n + ratio p s (s a unit tangent at angle alpha)."""
    g = np.linspace(-1, 1, n_grid); X, Y = np.meshgrid(g, g); m = X.ravel() ** 2 + Y.ravel() ** 2 <= 1
    c0 = np.c_[X.ravel()[m], Y.ravel()[m], np.zeros(m.sum())]; Rm = rot(tilt, azim, spin)
    c = c0 @ Rm.T; n = np.tile(Rm @ [0, 0, 1.0], (len(c), 1)); s = Rm @ [np.cos(alpha), np.sin(alpha), 0.0]
    A = np.full(len(c), (2.0 / (n_grid - 1)) ** 2)
    return c, n, A, -p * n + ratio * p * s, ratio


def cylinder_patch(radius, half_angle, half_len, p, ratio, n_grid=12):
    """Patch of a cylinder (axis y): normals (sin phi, 0, cos phi); pressure p, shear ratio * p along the axis."""
    ph, y = np.meshgrid(np.linspace(-half_angle, half_angle, n_grid), np.linspace(-half_len, half_len, n_grid))
    ph, y = ph.ravel(), y.ravel()
    c = np.c_[radius * np.sin(ph), y, radius * np.cos(ph)]; n = np.c_[np.sin(ph), np.zeros_like(ph), np.cos(ph)]
    A = np.full(len(c), radius * (2 * half_angle / (n_grid - 1)) * (2 * half_len / (n_grid - 1)))
    return c, n, A, -p * n + ratio * p * np.array([0, 1.0, 0]), ratio


# ---- the property, written once ---------------------------------------------------------------------------------------------------
def prop_analytic_mu(face_mu, c, n, A, tv, want):
    r = face_mu(c, n, A, tv); got = r['mu_drop']
    assert np.isfinite(got), f'mu_req {got} for a fully compressed face'
    assert want * (1 - 1e-6) - 1e-7 <= got <= want * POLY * (1 + 1e-6) + 1e-7, f'mu_req {got:.5f}, analytic {want:.5f} (16-gon bound {want * POLY:.5f})'
    assert abs(r['mu_scaled'] - got) <= 1e-6 * max(1.0, got), 'no tension on the face, yet mu_scaled differs from mu_drop'


def twin_flat_face(c, n, A, tv):
    """e02: one face normal (global z) for every element, friction in the X-Y plane."""
    return e03.face_mu(c, np.tile([0, 0, 1.0], (len(c), 1)), A, tv)


# ---- production code must satisfy it ---------------------------------------------------------------------------------------------
@pytest.mark.fe('FE-737')
@settings(max_examples=25)
@given(tilt=st.floats(0.0, 1.2), azim=st.floats(0.0, 2 * np.pi), spin=st.floats(0.0, 2 * np.pi), p=st.floats(0.2, 5.0),
       ratio=st.floats(0.0, 1.5), alpha=st.floats(0.0, 2 * np.pi))
def test_flat_face_of_any_orientation_gives_the_traction_ratio(tilt, azim, spin, p, ratio, alpha):
    c, n, A, tv, want = flat_face(tilt, azim, spin, p, ratio, alpha)
    prop_analytic_mu(e03.face_mu, c, n, A, tv, want)


@pytest.mark.fe('FE-737')
@settings(max_examples=25)
@given(radius=st.floats(1.0, 30.0), half_angle=st.floats(0.05, 1.1), half_len=st.floats(0.3, 3.0), p=st.floats(0.2, 5.0), ratio=st.floats(0.0, 1.5))
def test_curved_cylinder_patch_gives_the_shear_to_pressure_ratio(radius, half_angle, half_len, p, ratio):
    c, n, A, tv, want = cylinder_patch(radius, half_angle, half_len, p, ratio)
    prop_analytic_mu(e03.face_mu, c, n, A, tv, want)


# ---- the property must catch the flat-face assumption ------------------------------------------------------------------------------
@pytest.mark.fe('FE-737')
def test_property_catches_the_flat_face_assumption():
    th = np.radians(15)                                                     # e03 self-test case 3: block on a 15 deg incline, vertical load
    c, n, A, _, _ = flat_face(th, 0.0, 0.0, 1.0, 0.0, 0.0); tv = np.tile([0, 0, -1.0], (len(c), 1))
    prop_analytic_mu(e03.face_mu, c, n, A, tv, np.tan(th))
    assert_catches(prop_analytic_mu, twin_flat_face, c, n, A, tv, np.tan(th))                       # flat assumption: mu 0
    assert_catches(prop_analytic_mu, twin_flat_face, *cylinder_patch(10.0, 1.0, 1.0, 1.0, 0.4))      # curved face: off by the mean cosine
