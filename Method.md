# PC-591 certificate construction

The certificate gives a universal upper bound on the three-dimensional Lieb–Oxford constant in the normalization of Physics Commons PC-591. The bound applies to every particle number and every admissible symmetric distribution with finite Coulomb energies and density in $L^{4/3}$. Determining the sharp value would additionally require a matching lower bound.

## From radial measures to an upper bound

At radii $r_i>0$, let $p_i$ be the masses of a radial probability measure. Let each row of $Z$ be a signed shell measure of total mass zero. The certificate takes the auxiliary unit-mass measure equal to $p$, so the signed interaction weights are

    Wᵢⱼ = pᵢ pⱼ − Σₗ Zₗᵢ Zₗⱼ.

Write $K(u,v)$ for the sum of the two-shell screening deficits with these weights. The certificate specifies a nonnegative function $h$ on an increasing grid of radii. It interpolates linearly in $1/u$ between consecutive nodes and uses the prescribed estimates at the origin and at infinity. The sufficient inequality is

    2 K(u,v) ≤ h(u)/v³ + h(v)/u³    for every u,v > 0.

With $D=\sum_{i,j}p_i p_j/(2\max(r_i,r_j))$ and $A=\int_0^\infty h(u)u^{-2}\,du$, the multi-channel screening bound gives $C_{\mathrm{LO}}^3 \leq (27/2)\pi D^2 A$. This uses the shell formulation registered for PC-591, building on the indirect-energy bound of Lewin, Lieb and Seiringer and Li's multi-channel construction. [Lewin, Lieb and Seiringer](https://arxiv.org/abs/2203.12473) · [Ye Li's data and code](https://github.com/pkupkupku123/improvement-lieb-oxford-bound) · [Physics Commons PC-591](https://openrsi.foundation/openrsi-physics/#commons/p/PC-591)

## Finding the certificate

The search started from the radii and signed measures in Ye Li's published five-channel data. We merged nearby supports, fitted new positive-semidefinite covariance matrices on the zero-mass subspace, and optimized the shell probabilities. We introduced new covariance directions using the dual weights of the sampled allocation inequalities. We then adjusted shell locations and weights, and optimized the values of $h$ by linear programming. Grid refinement used the estimated effect of each cell on the integral. Compact variants also tested the effect of deleting nodes. OpenAI Codex assisted with the construction and verification.

The delivered JSON gives integer numerators and integer scales for every radius, mass and allocation. The optimizer and the original five-channel data are only needed for the search. The official verifier can check the delivered JSON on its own.

## What the verifier proves

The verifier checks exact mass and sign constraints, the analytic endpoint estimates, and the two-variable inequality across the full middle domain. On each rectangle it first tests a monotonicity bound. Where necessary it subdivides and checks the corners with a rigorous curvature allowance for interpolation. It recomputes $D$, the integral bound, an upper bound for $\pi$, and the comparison with the registered record in rational arithmetic. The upper-bound objective is rounded upward to a binary64 number.

The included `audit_objective.py` separately sums the certificate's integral in rational arithmetic and computes a decimal upper bound using Machin's formula. It checks the reported constant. The domain verification is provided by the official V2 checker.
