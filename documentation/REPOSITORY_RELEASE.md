# GitHub release settings

| Setting | Value |
| --- | --- |
| Repository name | `pokemon-grading-replication` |
| Description | Replication materials for “Gotta Grade ’Em All? Grading Costs and Resale Prices in the Pokémon Card Market.” |
| Release tag | `v1.0.0` |
| Author | Junwon Lee (이준원), Independent Researcher |
| Affiliation | Undergraduate Student, Dankook University, Republic of Korea |
| ORCID | [0009-0008-7951-646X](https://orcid.org/0009-0008-7951-646X) |

GitHub topics: `pokemon`, `trading-cards`, `cultural-collectibles`, `third-party-grading`, `resale-markets`, `reproducible-research`, `empirical-research`, `research-data`, `python`, `grading-fees`.

The v1.0.0 tag identifies the validated Git tree and its matching convenience ZIP. Confirm the repository is public and enable the Zenodo integration before publishing the GitHub Release. The integration archives the tagged repository contents. The convenience ZIP is also attached to the GitHub Release. [Reproduction guide](REPRODUCE.md) · [Zenodo integration](https://help.zenodo.org/docs/vcs/enable-repository/)

The [workflow](../.github/workflows/validate.yml) checks the public release on push and pull request and can run on demand. It installs the public synthetic-test dependencies and accesses no provider API. A successful run requires the tracked files and release manifests to agree. If a later version changes tracked files, update the two hash ledgers as part of that version.
