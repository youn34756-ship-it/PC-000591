# PC-591 work log

On 3 December 2026 we used Ye Li's published five-channel certificate as a starting point. A preliminary calculation tightened the large-radius estimate for those data. We then constructed a new certificate in the format required by the Physics Commons V2 verifier.

We compressed the shell support and optimized shell probabilities and signed covariance channels. A 50-shell candidate passed the original checker at L1 with objective 1.5355321286542791. Further optimization of the support, covariance and control grid produced a 98-shell, 16-channel candidate that passed at L3 with objective 1.5341190541159457.

We refined intervals with large estimated contributions to the verification error and tested possible merges. The submitted 98-shell certificate retains 1,243 finite intervals. The original verifier accepted it at L3 after checking 702,585 rectangles and returned the upward-rounded binary64 objective 1.533854377386614. An independent rational calculation of the objective gives the upward decimal bound 1.5338543774. The verifier output, final certificate and reproducibility instructions accompany this log.
