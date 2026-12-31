# Install your refreshed GitHub profile

This package is for **ShivamxAI/ShivamxAI**, the special repository that renders your GitHub profile. Nothing was pushed to GitHub by ChatGPT.

## 1. Upload the complete package

Extract the ZIP. Copy its contents into your profile repository root, including the hidden `.github` directory. Do not put them inside a nested `profile-refresh` folder.

The recommended Windows PowerShell workflow is:

```powershell
git clone https://github.com/ShivamxAI/ShivamxAI.git
cd ShivamxAI
```

In File Explorer, copy the extracted files/folders into that cloned directory. Allow the README replacement; keep unrelated existing files. If the destination already has a same-named workflow, script or asset, review the difference before replacing it.

```powershell
git status
git add README.md assets/ scripts/ .github/workflows/profile-assets.yml tests/ SETUP.md
git commit -m "Refresh profile and automate GitHub activity assets"
git push origin main
```

Alternatively, use GitHub's **Add file → Upload files** page to upload the entire structure, preserving all paths. If the hidden workflow directory is skipped, create `.github/workflows/profile-assets.yml` separately in the repository.

## 2. Enable and run the workflow

- Open your repository: https://github.com/ShivamxAI/ShivamxAI
- Under **Settings → Actions → General**, ensure GitHub Actions is allowed for this repository. Allow GitHub-authored actions, including the checkout action.
- Confirm the repository/organization allows the workflow to request `contents: write` for its own token. If you get a 403 during push, check the Workflow permissions setting and any branch protections; do not disable protections casually.
- Visit **Actions → Refresh profile assets → Run workflow**, select **main**, and run it.
- After it succeeds, refresh your GitHub profile. The generated files are committed under `assets/`.

No personal access token or extra secret is needed for the intended public-profile setup: the workflow uses its automatic `GITHUB_TOKEN`. If a GitHub API request or push fails, review the workflow logs. The previous committed images remain intact.

## 3. Ongoing updates

The workflow is scheduled daily at 02:17 UTC (07:47 IST); GitHub may delay scheduled jobs. It also runs after a change to the workflow or generator on main. Public repository scheduled workflows can be disabled by GitHub after prolonged repository inactivity; use the Actions tab to re-enable if needed. No third-party rendering endpoint, publishing branch, or custom hosting is required.

The first upload contains clearly labelled placeholders, not fabricated statistics. After the first successful run, the public repository metrics, language composition, visible contribution totals/streaks and animated contribution snake are generated from the GitHub API. Statistics exclude forks and private repositories from repository totals; calendar visibility follows GitHub's API and settings. The language breakdown is by bytes, not proficiency. No public visitor counter is included because GitHub does not provide equivalent anonymous profile-view counts through this pipeline.

SVG animation support can vary by viewer and reduced-motion settings; the graphics remain readable as static images. GitHub may cache image updates temporarily.

## Package structure

- `README.md` — profile content and relative asset links
- `assets/` — animated banner, typing effect, social labels and initial stats/snake cards
- `scripts/generate_profile.py` — Python standard-library generator
- `.github/workflows/profile-assets.yml` — automatic refresh workflow
- `tests/test_generator.py` — offline smoke tests
- `SETUP.md` — this guide

Run the offline tests with `python -m unittest discover -s tests -v` from the repo root. Live API and GitHub push validation happens on your first workflow run.
