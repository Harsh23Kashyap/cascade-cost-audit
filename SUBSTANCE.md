# Substance

## What an expert learns

The released code prices every ensemble tier of Agreement-Based Cascading at 0 USD (a zip is emptied before its costs are summed), and when every tier is paid for, 6 of the 8 released ABC configurations are dominated by a configuration that costs no more at no lower released accuracy (2 of 8 as released, 3 of 8 at the cheapest price the token band allows), while the paper's top saving on OVERRULING, 25.86 times cheaper than FrugalGPT at 3 levels, becomes 2.76 times under named assumptions (1.11 to 5.09 for any tier-2 share).

## Strongest objection

"The released CSVs may come from a code path that did count tier 1, so the bug in the repository need not have touched the reported numbers." The released numbers argue against this on their own: on OVERRULING the ABC 3-level cost (0.0624 USD) is below the ABC 2-level cost (0.0916 USD) and below one pass of the three tier-1 models on the same 960 rows (0.254 USD), which a cascade that sends every row to tier 1 cannot do. The upstream EnsembleCascade on a no-network mock gives the same pattern (0.00352 USD reported, the tier-2 cost; 0.00488 USD with the one-line fix), and Figure 5's values equal the CSV costs times 1,000. The package still says "consistent with": run.py at the same commit raises TypeError, so the exact script behind the CSVs is not in the repository, and only the authors can confirm. A second objection is that local 4-bit copies are not Together's endpoints. The dominance table and the 2.76 point use released numbers only; the local runs set the conditional interval (2.67 to 2.86) and supply the row deferral rate, at which the ratio is 3.55. The 1.11 to 5.09 bracket needs no assumption about the share. A third objection is that the local generations came from mixed servers, retries and two context settings and might not repeat. All 18 tier-1 blocks were generated again in a fresh environment (AMENDMENT-6): 17,640 of 17,640 rows match the first run in every field except wall time, and the conditional interval ends move by 0.0 against a sealed tolerance of 0.05.

## Auditor verdict

Accept (re-check of 14 Dec, after the site fix round). The research is unchanged since the last audit. I recomputed the 25.86 replay from the released CSV and reread the zip bug at commit 4c44c61, and my own script matched the 17,640 regenerated rows to the first run in every field except wall time and rejected 5 of 5 planted corruptions. Details in AUDIT.md.
