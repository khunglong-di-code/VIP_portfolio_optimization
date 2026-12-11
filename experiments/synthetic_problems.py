"""Hai họ VI chéo, O(N) mỗi lời gọi; không nghịch đảo ma trận.

Cấu trúc chéo là giới hạn được công bố, không đại diện mọi ma trận SPD.
"""
from dataclasses import dataclass
import hashlib

import numpy as np


def soft_threshold(z, threshold):
    return np.sign(z) * np.maximum(np.abs(z) - threshold, 0.0)


@dataclass
class SyntheticProblem:
    family: str
    dimension: int
    condition: float
    seed: int
    q: np.ndarray
    m: np.ndarray
    b: np.ndarray
    x_star: np.ndarray
    x0: np.ndarray
    t: np.ndarray
    z: np.ndarray
    sigma1: float
    sigma2: float

    @property
    def problem_id(self):
        return f"{self.family}_n{self.dimension}_k{self.condition:g}_s{self.seed}"

    @property
    def L(self):
        return float(np.max(self.q))

    def B(self, x):
        # Dạng q*x+b là gradient tuyến tính đúng của cả hai họ.
        return self.q*x + self.b

    def prox(self, z, gamma):
        if self.family == "linear":
            # Giải hệ chéo (I+gamma M)y=z, không lập nghịch đảo.
            return z/(1.0+gamma*self.m)
        return soft_threshold(z, gamma*self.sigma1)

    def objective(self, x):
        if self.family == "linear":
            return float(0.5*np.dot((self.m+self.q)*x, x)+np.dot(self.b, x))
        return float(0.5*np.linalg.norm(self.t*x-self.z)**2
                     + self.sigma1*np.linalg.norm(x, 1)+self.sigma2*np.dot(x, x))

    def objective_gap(self, x):
        if self.family == "linear":
            e = x-self.x_star
            return float(0.5*np.dot((self.m+self.q)*e, e))
        # Dạng KKT tránh trừ hai objective lớn gần bằng nhau.
        e = x-self.x_star
        gradient_at_star = self.q*self.x_star+self.b
        return float(0.5*np.dot(self.q*e, e)+np.dot(gradient_at_star, e)
                     + self.sigma1*(np.linalg.norm(x, 1)-np.linalg.norm(self.x_star, 1)))

    def checksum(self):
        digest = hashlib.sha256()
        for a in (self.q, self.m, self.b, self.x_star, self.x0, self.t, self.z):
            digest.update(a.astype("<f8").tobytes())
        return digest.hexdigest()


def make_problem(family, dimension, condition, seed, *, sigma1=0.05, sigma2=0.1):
    if family not in ("linear", "l1"):
        raise ValueError("Họ bài toán không hợp lệ.")
    if not isinstance(dimension, int) or dimension < 2 or not np.isfinite(condition) or condition < 1:
        raise ValueError("N phải >=2, condition phải >=1 hữu hạn.")
    if not (np.isfinite(sigma1) and sigma1 > 0 and np.isfinite(sigma2) and 0 < sigma2 < 0.5):
        raise ValueError("sigma1>0, 0<sigma2<.5 để phổ được xây dương.")
    rng = np.random.default_rng(seed)
    spectrum = np.geomspace(1.0, float(condition), dimension)[rng.permutation(dimension)]
    target = rng.choice([-1., 1.], dimension)*rng.uniform(0.25, 1.25, dimension)
    x0 = np.random.default_rng(seed+10000).normal(size=dimension)
    if family == "linear":
        m = rng.uniform(0.1, 0.3, dimension)
        q = spectrum-m
        b = -spectrum*target
        # Nghiệm tham chiếu: giải hệ chéo (M+Q)x=-b.
        x_star = -b/(m+q)
        t, z = np.empty(0), np.empty(0)
    else:
        q = spectrum
        m = np.zeros(dimension)
        t = np.sqrt(q-2*sigma2)
        target[rng.random(dimension) < 0.35] = 0.
        subgradient = np.where(target != 0, np.sign(target), rng.uniform(-0.7, 0.7, dimension))
        z = (q*target+sigma1*subgradient)/t
        b = -t*z
        # Nghiệm giải tích độc lập từ KKT, không gọi thuật toán được khảo sát.
        x_star = soft_threshold(t*z, sigma1)/q
    return SyntheticProblem(family, dimension, float(condition), seed, q, m, b,
                            x_star, x0, t, z, sigma1, sigma2)


def validate_problem(problem):
    """Kiểm tra KKT, prox, gradient, Lipschitz trên vector tổng hợp độc lập."""
    p = problem
    rng = np.random.default_rng(p.seed+20000)
    v, direction = rng.normal(size=(2, p.dimension))
    gradient = p.B(p.x_star)
    if p.family == "linear":
        kkt = np.linalg.norm(p.m*p.x_star+gradient)
        spectrum = p.m+p.q
        y = p.prox(v, .37)
        prox_error = np.linalg.norm((1+.37*p.m)*y-v)
    else:
        active = p.x_star != 0
        active_error = np.max(np.abs(gradient[active]+p.sigma1*np.sign(p.x_star[active])), initial=0.)
        zero_error = np.max(np.maximum(np.abs(gradient[~active])-p.sigma1, 0.), initial=0.)
        kkt = max(active_error, zero_error)
        spectrum = p.q
        y = p.prox(v, .37)
        sub = (v-y)/.37
        active = y != 0
        prox_error = max(np.max(np.abs(sub[active]-p.sigma1*np.sign(y[active])), initial=0.),
                         np.max(np.maximum(np.abs(sub[~active])-p.sigma1, 0.), initial=0.))
    h = 1e-6
    smooth = lambda x: .5*np.dot(p.q*x, x)+np.dot(p.b, x)
    finite_difference = (smooth(v+h*direction)-smooth(v-h*direction))/(2*h)
    gradient_error = abs(finite_difference-np.dot(p.B(v), direction))/(1+abs(finite_difference))
    fixed_residual = np.linalg.norm(p.x_star-p.prox(p.x_star-p.B(p.x_star)/p.L, 1/p.L))
    lipschitz_ratio = np.linalg.norm(p.B(v+direction)-p.B(v))/np.linalg.norm(direction)
    assert np.all(p.m >= 0) and np.all(p.q > 0) and np.all(spectrum > 0)
    assert np.isclose(np.max(spectrum)/np.min(spectrum), p.condition, rtol=1e-12)
    assert kkt < 1e-10 and prox_error < 1e-10 and fixed_residual < 1e-10
    assert gradient_error < 1e-6 and lipschitz_ratio <= p.L*(1+1e-12)
    assert np.all(np.isfinite(p.x0)) and np.isfinite(p.objective(p.x_star))
    return dict(problem_id=p.problem_id, family=p.family, dimension=p.dimension,
                condition=p.condition, seed=p.seed, L=p.L, gamma_ref=1/p.L,
                kkt_residual=float(kkt), prox_error=float(prox_error),
                reference_residual=float(fixed_residual), gradient_relative_error=float(gradient_error),
                lipschitz_test_ratio=float(lipschitz_ratio), data_sha256=p.checksum())
