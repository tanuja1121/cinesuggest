# Publish your internship project on GitHub

First run the local website and understand the recommendation algorithm. The
assignment requires **two** projects; this repository covers only the Movie
Recommendation System.

## Prepare the source-code repository

1. Install Git for Windows if needed (https://git-scm.com/download/win).
2. On GitHub, sign in and create a new repository called `cinesuggest`.
   Set visibility as appropriate for your internship. Create an empty repository.
3. Open the extracted **cinesuggest** folder in VS Code. Do not drag and drop
   the whole private ZIP into a repository.
4. Open PowerShell and run:

   ```powershell
   git init
   git add .
   git status
   ```

   Review the files before making the commit. **Do not include** the
   `instance/` directory, `.venv/`, `data/ratings_snapshot.json`
   or the cached movie poster files in `static/images/`. The provided
   `.gitignore` excludes these by default. The open-license background image
   may be committed with its credit in README.
5. Configure Git name/email if required and commit:

   ```powershell
   git commit -m "Build multilingual content-based movie recommendation system"
   git branch -M main
   git remote add origin https://github.com/YOUR-USERNAME/cinesuggest.git
   git push -u origin main
   ```

   Replace YOUR-USERNAME with your actual GitHub username. Sign in if requested.
6. Open your repository link, confirm README and code are visible, and test
   a clean copy. Without the local IMDb rating snapshot, rating filters and
   vote count sorting have no public movie scores; personal ratings still work.
   The optional local refresh script is included for permitted educational use.

**Data:** IMDb non-commercial ratings may not be republished. Movie poster artwork
belongs to the respective rights holders. Obtain permission before publicly
deploying or redistributing posters; use original/licensed placeholders if needed.
Source links are retained in the catalog for attribution. Avoid uploading the private
ZIP or any private offer letter to GitHub.

## LinkedIn alternative

Write a short post describing what you built and what you learned. Mention Python,
Flask, scikit-learn, TF-IDF and cosine similarity, the three languages and the
personalized ratings feature. Include a screen recording of your own local app
only if you have permission to show third-party artwork; otherwise use the
source-code repository and a licensed visual.

## Submission email

After completing both selected projects, email the two project links along with
your own offer letter to the address supplied by the internship coordinator.
Check the address, attachments and links before sending. Do not upload the
offer letter publicly.
