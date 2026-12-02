# GitHub release settings

| Setting | Value |
| --- | --- |
| Repository name | `pokemon-grading-replication` |
| Description | Replication materials for Third-Party Grading and Asymmetric Fee Coverage in the Pokémon Card Resale Market. |
| Release tag | `v1.0.0` |
| Author | Junwon Lee (이준원), Independent Researcher |
| Affiliation | Undergraduate Student, Dankook University, Republic of Korea |
| ORCID | [0009-0008-7951-646X](https://orcid.org/0009-0008-7951-646X) |

GitHub topics: `pokemon`, `trading-cards`, `cultural-collectibles`, `third-party-grading`, `resale-markets`, `reproducible-research`, `empirical-research`, `research-data`, `python`, `grading-fees`.

Extract the release ZIP into the root of the local repository. Its root already contains the README, citation file, licenses and hidden configuration. Add the full file tree, including dotfiles, to the default branch. Set the repository description and topics in the GitHub About panel. Run the public checks before tagging the commit and publishing release v1.0.0. GitHub reads the root citation file from the default branch. [Reproduction guide](REPRODUCE.md) · [GitHub citation documentation](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files)

The [workflow](../.github/workflows/validate.yml) checks the public release on push and pull request and can run on demand. It installs the public synthetic-test dependencies and accesses no provider API. A successful run requires the tracked files and release manifests to agree. If a later version changes tracked files, update the two hash ledgers as part of that version. The GitHub release can be connected to Zenodo after publication.
