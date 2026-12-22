import numpy as np
from scipy.optimize import linprog, minimize

# ============================================================
# Guard-Notch Quasi-Elliptic NGD (GN-NGD) Synthesis Engine
# 1. Exact Hilbert-LP target generation
# 2. Vector Fitting (Gustavsen-Semlyen) to complex target
# 3. Direct pole-zero minimax polish for strict specs
# ============================================================

u_in = np.linspace(0, 1.0, 51)
u_mid = np.linspace(1.0, 5.0, 161)[1:]
u_out = np.geomspace(5.0, 300.0, 80)[1:]
u = np.concatenate([u_in, u_mid, u_out])
M = len(u) - 1
w_eval = 0.5 * (u_in[:-1] + u_in[1:])
K = len(w_eval)

T = np.zeros((K, M))
for i, w in enumerate(w_eval):
    for k in range(M):
        a, b = u[k], u[k+1]
        T[i, k] = (1.0 / np.pi) * np.log((abs(b**2 - w**2) + 1e-15) / (abs(a**2 - w**2) + 1e-15))

du = np.diff(u)
A_mat = np.tril(np.ones((M, M))) * du[None, :]
Np_per_dB = np.log(10) / 20.0

def get_lp_target(A_dB, pb_max_dB=3.0, ripple=0.07, w_ro=300.0, ro_dB=0.0):
    c = np.zeros(M + 1)
    c[-1] = -1.0
    row1 = np.hstack([-T, np.full((K, 1), 1.0 - ripple)])
    row2 = np.hstack([T, np.full((K, 1), -(1.0 + ripple))])
    w_grid = u[1:]
    ub_dB = np.where(w_grid <= 1.0 + 1e-12, pb_max_dB, np.where(w_grid <= w_ro, A_dB, ro_dB))
    lb_dB = np.where(w_grid <= 1.0 + 1e-12, 0.0, -30.0)
    A_ub = np.vstack([row1, row2, np.hstack([A_mat, np.zeros((M, 1))]), np.hstack([-A_mat, np.zeros((M, 1))])])
    b_ub = np.concatenate([np.zeros(K), np.zeros(K), ub_dB * Np_per_dB, -lb_dB * Np_per_dB])
    res = linprog(c, A_ub=A_ub, b_ub=b_ub, bounds=[(None, None)]*M + [(0, None)], method='highs')
    s = res.x[:M]
    tau0 = res.x[-1]

    alpha_knots = np.concatenate([[0.0], A_mat @ s])
    # Compute phi(w) by integrating dphi/dw on a fine grid offset from knots
    w_fine = np.concatenate([np.linspace(0.0, 1.5, 800), np.linspace(1.5, 5.0, 400)[1:], np.geomspace(5.0, 80.0, 200)[1:]])
    wm = 0.5 * (w_fine[:-1] + w_fine[1:]) + 1e-7
    a_k = u[:-1][None, :]
    b_k = u[1:][None, :]
    wm2 = (wm**2)[:, None]
    dphi = (1.0 / np.pi) * (np.log((np.abs(b_k**2 - wm2) + 1e-12) / (np.abs(a_k**2 - wm2) + 1e-12)) @ s)
    phi_fine = np.concatenate([[0.0], np.cumsum(dphi * np.diff(w_fine))])

    w_fit = np.concatenate([np.linspace(0.0, 1.0, 70), np.linspace(1.015, 2.5, 70), np.geomspace(2.6, 50.0, 50)])
    alpha_w = np.interp(w_fit, u, alpha_knots)
    phi_w = np.interp(w_fit, w_fine, phi_fine)
    H_target = np.exp(alpha_w + 1j * phi_w)
    return tau0, w_fit, H_target

def fit_rational_vf(w_fit, H_target, order, n_iter=20):
    n_pairs = order // 2
    p_im = np.concatenate([np.linspace(0.25, 1.25, max(2, n_pairs - 2)), np.geomspace(1.4, 5.0, n_pairs - max(2, n_pairs - 2))])
    p_pos = -0.15 * p_im + 1j * p_im
    s = 1j * w_fit
    # Relative weighting so log-magnitude and phase accuracy are balanced across passband and OOB
    wt = np.where(w_fit <= 1.0, 4.0, np.where(w_fit <= 1.4, 2.5, 0.8)) / (np.abs(H_target) + 0.05)

    for it in range(n_iter):
        C_re = []
        for p in p_pos:
            C_re.append(1.0/(s - p) + 1.0/(s - np.conj(p)))
            C_re.append(1j/(s - p) - 1j/(s - np.conj(p)))
        C = np.column_stack(C_re)
        A_sys = np.column_stack([C, np.ones(len(s)), -H_target[:, None] * C])
        Aw = A_sys * wt[:, None]
        bw = H_target * wt
        M_real = np.vstack([np.real(Aw), np.imag(Aw)])
        rhs_real = np.concatenate([np.real(bw), np.imag(bw)])
        # Column scaling for numerical stability
        col_norm = np.linalg.norm(M_real, axis=0) + 1e-12
        sol, _, _, _ = np.linalg.lstsq(M_real / col_norm[None, :], rhs_real, rcond=1e-10)
        sol = sol / col_norm
        t_coeff = sol[order+1:]

        A_ss = np.zeros((order, order))
        b_ss = np.zeros(order)
        c_ss = np.zeros(order)
        for k in range(n_pairs):
            pr, pi = np.real(p_pos[k]), np.imag(p_pos[k])
            A_ss[2*k:2*k+2, 2*k:2*k+2] = [[pr, pi], [-pi, pr]]
            b_ss[2*k] = 2.0
            c_ss[2*k] = t_coeff[2*k]
            c_ss[2*k+1] = t_coeff[2*k+1]
        new_poles = np.linalg.eigvals(A_ss - np.outer(b_ss, c_ss))
        # Mirror unstable poles into LHP
        new_poles = np.where(np.real(new_poles) > 0, -np.real(new_poles) + 1j*np.imag(new_poles), new_poles)
        cplx_p = [p for p in new_poles if np.imag(p) > 1e-8]
        real_p = sorted([np.real(p) for p in new_poles if abs(np.imag(p)) <= 1e-8])
        # Pair real poles as slightly split complex pairs if needed to keep exact representation
        p_list = list(cplx_p)
        for j in range(0, len(real_p) - 1, 2):
            p_list.append(0.5*(real_p[j] + real_p[j+1]) + 1e-4j)
        if len(p_list) == n_pairs:
            p_pos = np.array(p_list)

    # Final residue fit
    C_re = []
    for p in p_pos:
        C_re.append(1.0/(s - p) + 1.0/(s - np.conj(p)))
        C_re.append(1j/(s - p) - 1j/(s - np.conj(p)))
    C = np.column_stack(C_re)
    A_sys = np.column_stack([C, np.ones(len(s))])
    Aw = A_sys * wt[:, None]
    bw = H_target * wt
    M_real = np.vstack([np.real(Aw), np.imag(Aw)])
    rhs_real = np.concatenate([np.real(bw), np.imag(bw)])
    col_norm = np.linalg.norm(M_real, axis=0) + 1e-12
    sol, _, _, _ = np.linalg.lstsq(M_real / col_norm[None, :], rhs_real, rcond=1e-10)
    sol = sol / col_norm
    r_coeff = sol[:order]
    d_val = sol[order]

    A_ss = np.zeros((order, order))
    b_ss = np.zeros(order)
    c_ss = np.zeros(order)
    for k in range(n_pairs):
        pr, pi = np.real(p_pos[k]), np.imag(p_pos[k])
        A_ss[2*k:2*k+2, 2*k:2*k+2] = [[pr, pi], [-pi, pr]]
        b_ss[2*k] = 2.0
        c_ss[2*k] = r_coeff[2*k]
        c_ss[2*k+1] = r_coeff[2*k+1]
    zeros = np.linalg.eigvals(A_ss - np.outer(b_ss, c_ss) / d_val)
    zeros = np.where(np.real(zeros) > 0, -np.real(zeros) + 1j*np.imag(zeros), zeros)
    poles = np.concatenate([p_pos, np.conj(p_pos)])
    return zeros, poles

def polish_pz(zeros_init, poles_init, A_target, pb_limit, rip_limit=0.095, min_re=0.025):
    # Group into conjugate pairs (or real pairs)
    z_pos = [z for z in zeros_init if np.imag(z) >= 0]
    p_pos = [p for p in poles_init if np.imag(p) >= 0]
    # Keep exact half count
    n_z = len(zeros_init) // 2
    n_p = len(poles_init) // 2
    z_pos = sorted(z_pos, key=lambda x: np.imag(x))[:n_z]
    p_pos = sorted(p_pos, key=lambda x: np.imag(x))[:n_p]
    if len(z_pos) < n_z:
        # Handle real zeros
        z_real = sorted([z for z in zeros_init if abs(np.imag(z)) < 1e-7], key=lambda x: np.real(x))
        while len(z_pos) < n_z and len(z_real) >= 2:
            z_pos.append(0.5*(z_real.pop() + z_real.pop()))
    z_pos = np.array(z_pos)
    p_pos = np.array(p_pos)

    w_in = np.linspace(0, 1.0, 81)
    w_out = np.concatenate([np.linspace(1.0, 3.0, 80)[1:], np.geomspace(3.0, 200.0, 40)[1:]])
    w_all = np.concatenate([w_in, w_out])

    def unpack(x):
        a = np.exp(x[0:n_z]) + min_re
        b = np.abs(x[n_z:2*n_z])
        c = np.exp(x[2*n_z:2*n_z+n_p]) + min_re
        d = np.abs(x[2*n_z+n_p:2*n_z+2*n_p])
        return np.concatenate([-a + 1j*b, -a - 1j*b]), np.concatenate([-c + 1j*d, -c - 1j*d])

    def eval_m(zeros, poles):
        jw = 1j * w_all[:, None]
        num = np.prod((jw - zeros[None, :]) / (-zeros[None, :]), axis=1)
        den = np.prod((jw - poles[None, :]) / (-poles[None, :]), axis=1)
        mag_dB = 20.0 * np.log10(np.abs(num / den) + 1e-15)
        wi = w_in[:, None]
        zr, zi = np.real(zeros)[None, :], np.imag(zeros)[None, :]
        pr, pi = np.real(poles)[None, :], np.imag(poles)[None, :]
        ngd = np.sum((-zr) / (zr**2 + (wi - zi)**2), axis=1) - np.sum((-pr) / (pr**2 + (wi - pi)**2), axis=1)
        mag_in = mag_dB[:len(w_in)]
        min_in = np.min(mag_in)
        pb_span = np.max(mag_in) - min_in
        A_inf = 20.0 * np.log10(np.prod(np.abs(poles)) / np.prod(np.abs(zeros)))
        oob_rise = max(np.max(mag_dB), A_inf) - min_in
        tau_mid = 0.5 * (np.max(ngd) + np.min(ngd))
        rip = 0.5 * (np.max(ngd) - np.min(ngd)) / max(tau_mid, 1e-9)
        fom = (tau_mid * 2.0) / np.sqrt(max(oob_rise, 1.0))
        return fom, tau_mid, oob_rise, pb_span, rip

    def obj(x):
        zeros, poles = unpack(x)
        fom, tau_mid, oob_rise, pb_span, rip = eval_m(zeros, poles)
        # Note: compute FOM using MIN in-band NGD or center NGD, and HARD-penalize ripple!
        pen = 0.0
        if pb_span > pb_limit: pen += 2000.0 * (pb_span - pb_limit)**2 + 50.0 * (pb_span - pb_limit)
        if oob_rise > A_target: pen += 500.0 * (oob_rise - A_target)**2 + 20.0 * (oob_rise - A_target)
        if rip > rip_limit: pen += 50000.0 * (rip - rip_limit)**2 + 200.0 * (rip - rip_limit)
        if tau_mid <= 0: pen += 2000.0 * (1 - tau_mid)**2
        return -fom + pen

    x0 = np.concatenate([
        np.log(np.maximum(-np.real(z_pos) - min_re, 1e-3)),
        np.abs(np.imag(z_pos)),
        np.log(np.maximum(-np.real(p_pos) - min_re, 1e-3)),
        np.abs(np.imag(p_pos))
    ])
    # Stage 1: Powell / Nelder-Mead or BFGS to settle into feasible region, Stage 2: refine
    res = minimize(obj, x0, method='BFGS', options={'maxiter': 500})
    res = minimize(obj, res.x, method='Nelder-Mead', options={'maxiter': 8000, 'xatol': 1e-4, 'fatol': 1e-4})
    res = minimize(obj, res.x, method='BFGS', options={'maxiter': 300})
    z_opt, p_opt = unpack(res.x)
    return z_opt, p_opt, eval_m(z_opt, p_opt)

if __name__ == '__main__':
    import os
    out_dir = os.path.dirname(os.path.abspath(__file__))
    print('=== VECTOR FITTING + STRICT FEASIBLE POLISH ON HILBERT-LP OPTIMA ===')
    configs = [
        # (Label, A_dB, pb_dB, order, min_re)
        ('1. Cons-Pure  N=8  A=20 PB=3.0', 20.0, 3.0,  8, 0.06),
        ('2. Cons-CoEq  N=10 A=28 PB=5.8', 28.0, 5.8, 10, 0.045),
        ('3. Cons-CoEq  N=12 A=30 PB=6.0', 30.0, 6.0, 12, 0.035),
        ('4. Aggr-Pure  N=12 A=42 PB=3.0', 42.0, 3.0, 12, 0.025),
        ('5. Aggr-Pure  N=14 A=48 PB=3.0', 48.0, 3.0, 14, 0.018),
        ('6. Aggr-Pure  N=16 A=52 PB=3.0', 52.0, 3.0, 16, 0.015),
    ]
    saved = {}
    for label, A_dB, pb_dB, order, mre in configs:
        tau0, wf, Ht = get_lp_target(A_dB, pb_max_dB=pb_dB, ripple=0.07)
        z_vf, p_vf = fit_rational_vf(wf, Ht, order)
        z_opt, p_opt, (fom, tau_mid, oob, pb, rip) = polish_pz(z_vf, p_vf, A_dB, pb_dB, rip_limit=0.095, min_re=mre)
        maxQ = max(np.max(np.abs(z_opt)/(2*(-np.real(z_opt)))), np.max(np.abs(p_opt)/(2*(-np.real(p_opt)))))
        print(f'{label:32s} | LP_FOM={2*tau0/np.sqrt(A_dB):.3f} -> Rat_FOM={fom:.4f} | A={oob:5.2f}dB, PB={pb:4.2f}dB, Rip=+-{rip*100:4.1f}%, |tau|*dw={2*tau_mid:.3f}, maxQ={maxQ:4.1f}')
        saved[label] = (z_opt, p_opt)
    np.savez(os.path.join(out_dir, 'synthesized_designs.npz'),
             **{f'z_{i}': saved[c[0]][0] for i, c in enumerate(configs)},
             **{f'p_{i}': saved[c[0]][1] for i, c in enumerate(configs)})
