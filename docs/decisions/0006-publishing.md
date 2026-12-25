# 0006: Docs site and publishing

Date: 2026-12-24. Status: accepted for Milestone 6.

## Decisions the owner made

| Question | Decision | Why |
|---|---|---|
| License | MIT, for the code only | Short and widely understood. The data keeps its sources' terms |
| Governance charter | Written for this project | Every rule can be checked in the repository |
| BI memo | A small finance team choosing between Hex, Power BI, Tableau and Looker | A realistic decision that depends on the semantic layer |

## Docs site choices

| Choice | Why | Cost |
|---|---|---|
| dbt's generated docs site | Built from the same YAML that is tested, so it cannot drift from the models | Plain look |
| One self-contained HTML file (`--static`) | Nothing to host but a file, and no outside requests | About 3 MB to load |
| Built in the CI job that runs the tests | The site is published only after every test passes | A failing test also delays documentation fixes |
| Published only from `main`, and only when the repository is public | GitHub Pages needs a public repository on the free plan | The publish step cannot be tested before then |
| Only the publish job can write to Pages | The jobs that run project code stay read-only | A separate job |

## Going public (2026-12-25)

- The project was published from a clean copy of the repository, to leave behind an early commit that contained
  personal data. The commit history is otherwise the same. Pull requests 1-7, which commit titles mention, are in
  the private original.
- `main` is protected: changes need a pull request, and both test jobs must pass. No approval is required, because
  the only owner cannot approve their own pull requests.

## Sources

[dbt docs command](https://docs.getdbt.com/reference/commands/cmd-docs),
[GitHub Pages workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).
