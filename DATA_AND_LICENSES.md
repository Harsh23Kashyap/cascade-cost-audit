# Data and licences

| Item | Source and revision | Licence | How it is used here |
|---|---|---|---|
| ABC code and released result CSVs | github.com/stevenkolawole/Agreement-Based-Cascading at 4c44c6110a92aef067df0006253b7ae20dea3ae4; Zenodo 10.5281/zenodo.23600474 (v1.0.0) and 10.5281/zenodo.23712393 (v1.0.1) | MIT | Imported from a local clone (11 files pinned by sha256 in src/abc_audit/upstream.py); this public distribution includes four MIT released aggregate CSVs with the upstream license. The website quotes seven lines of src/methods/base_cascade.py with attribution. |
| Paper | arXiv 2407.02348v4 | arXiv non-exclusive distribution | Read only; not redistributed. |
| OVERRULING | huggingface.co/datasets/LawInformedAI/overruling at 5d8dc61d7a9c38afd76374610bee4760551c88fb (original source Zheng et al., ICAIL 2021) | none stated on the dataset card | Local use only. No rows are redistributed; result files store row ids, gold labels and model answers. |
| HEADLINES | huggingface.co/datasets/steve1989/financial_news_headlines at 56ac3466432ce4caad0f608d29690feb218b5494 (original source Sinha and Khandait, FICC 2021) | none stated on the dataset card | Local use only, as for OVERRULING. |
| GSM8K, CoQA | not downloaded; only the released aggregate costs in the upstream CSVs are used | MIT; "other" | Point replay of released costs. |
| Llama 3 8B Instruct (llama3:8b-instruct-q4_K_M) | Ollama library | Meta Llama 3 Community License | Local tier-1 runs; weights kept in the shared cache, never in this package. |
| Llama 3.1 8B Instruct (llama3.1:8b-instruct-q4_K_M) | Ollama library | Llama 3.1 Community License | As above. |
| Gemma 2 9B Instruct (gemma2:9b-instruct-q4_K_M) | Ollama library | Gemma Terms of Use | As above. |
| Website components | tasteskill 2.5.1, Bricolage Grotesque, Figtree, Lucide | MIT; SIL OFL 1.1; SIL OFL 1.1; ISC | See THIRD_PARTY_NOTICES.md. |

The complete original package keeps model-output text, gold labels and row identifiers for private analysis. This public distribution omits those rows and model responses entirely.

Public distribution: the raw row/model-output files and private rerun workspaces are omitted rather than dropping selected label fields. Four MIT released aggregate CSVs are redistributed with their upstream license under vendor/released-results/. Website fonts, icons and motion notices are served under website/public/licenses/. The complete original package stays private for strict original-input checks.
