# curly-garbanzo

My first repository. Nothing is built here yet — right now this repo exists so I
have a safe place to learn how GitHub works.

This README is also my cheat sheet. If I forget what a word means, it's below.

---

## What a repository actually is

A repository — "repo" — is a project folder that remembers everything. Every
version of every file, forever. That's the whole idea. This one is called
`curly-garbanzo`.

Nothing here is permanent and nothing gets lost. Anything can be undone.

---

## The four words that matter

Everything else on GitHub is built out of these four.

### `repository`
The project folder, plus a complete record of every version it has ever had.

**On screen:** the whole page you land on.

### `commit`
One save point, with a short note saying what changed — like *"added the login
page"*. You can always go back to any commit.

**On screen:** the "N commits" line sitting just above the file list.

### `branch`
A private copy of the project to work in. `main` is the real, working version.
A branch can be broken freely — `main` doesn't notice until I say so.

**On screen:** the dropdown that says `main`, top-left of the file list.

### `pull request`
A request to fold a branch into `main`, showing every changed line first. It
means *"here's my work, please look before it goes in."*

**On screen:** the **Pull requests** tab. Green **Merge** button at the bottom.

---

## The loop

This is the whole job. It never gets more complicated than this.

| Step | What happens | Who does it |
|------|--------------|-------------|
| 1. Ask | Describe the change in plain English | Me |
| 2. Wait | Branch, edit, commit, push | Claude |
| 3. Read | Open the pull request, look at the changes | Me |
| 4. Merge | One button — the change becomes part of `main` | Me |

Then back to step 1. That's it.

Green lines in a pull request were added. Red lines were removed.

---

## The GitHub screen, decoded

Three tabs do real work:

- **Code** — my files
- **Issues** — my to-do list
- **Pull requests** — work waiting for my OK

### Safe to ignore for now

These are real features, but none of them are needed for the loop above. Worth
learning the day one is actually needed, and not before.

`Actions` · `Projects` · `Wiki` · `Insights` · `Security` · `Forks` ·
`Rebase` · `Stash` · `Submodules` · `Releases` · `Packages`

---

## Notes to self

- I never have to type git commands. I describe what I want; Claude drives.
- A branch cannot damage `main`. That's the entire point of branches.
- If something looks wrong in a pull request, I just don't click Merge.
- To change this file: ask Claude to edit `README.md` and open a pull request.

---

*First commit written with Claude Code. This file is meant to be edited — as
the repo grows into a real project, this should stop describing GitHub and
start describing the project instead.*
