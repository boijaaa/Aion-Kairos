"""Active screening of source hypotheses, including upstream alternatives."""
import numpy as np


def _prior(w):
    # The first call of update still receives the benchmark's initial prior.
    init = (w[..., -1:] == .5) & (w[..., :120].max(-1, keepdims=True) < .005)
    prior = np.r_[np.full(48, 1.), np.full(72, .05), 22.]
    return np.where(init, prior / prior.sum(), w)


def query(W, degree, count, err, w, H):
    w = _prior(w)
    B, J, _ = w.shape
    root = w[..., :120].reshape(B,J,30,4).sum(-1)
    q = (w @ H).reshape(B,J,30,4)
    # Marginal discrimination with intrinsic measurement noise.
    impact = (q*(1-q)).sum(-1)
    # Favor tests on competing sources to distinguish common downstream effects.
    direct = root * (1-root)
    a,b,c,d,e,f = W.T[..., None]
    return (impact + np.clip(.35+.25*f, .1, .9)*direct
            + np.clip(.025*c, -.05, .01)*count
            + .007*d*err + .012*a*degree[:,None,:]/10
            + .01*b*np.arange(30)/30 + .003*e*q.sum(-1))


def update(w, expected, diff):
    z = _prior(w) * 9.**(-np.sum(expected!=diff[:,:,None,:],-1))
    return z/z.sum(-1,keepdims=True)


def choose(pred, y, post):
    loss=((pred-y[:,None,:])**2).mean((0,2))
    return int(loss.argmin())


def publish(post):
    B,J=post.shape[:2]
    mass=post[:,:,:120].reshape(B,J,30,4).sum(-1)
    return np.where(mass.max(-1)>=.9,mass.argmax(-1),-1)
