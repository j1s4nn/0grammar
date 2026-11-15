# Brand and creator

## 1. Identity

| Field | Value |
|---|---|
| Brand | **j1s4nn** |
| Name | **Md Jisan Hossen** |
| Product | 0grammar |
| Tagline | The grammar checker that never phones home |

The brand is the handle, not the legal name: short, typeable, already used across platforms, and it
survives translation. The name appears once, in About, where a human wants to know who made the thing.

## 2. Links

Only verified links ship. An assumed handle is worse than no link: it sends users to a stranger.

| Platform | URL | Status |
|---|---|---|
| GitHub | `https://github.com/j1s4nn` | verified |
| Hugging Face | `https://huggingface.co/j1s4nn` | verified |
| GitHub Pages | `https://j1s4nn.github.io` | **confirm before release** |
| Kaggle | `https://www.kaggle.com/j1s4nn` | **confirm handle** |
| LinkedIn | TBD | **do not ship until confirmed** |
| X | TBD | **do not ship until confirmed** |

`assets/brand.json` holds the list with an `enabled` flag per link. The app renders only enabled
entries, so an unconfirmed profile cannot leak into a release.

## 3. Where it appears

| Surface | Content |
|---|---|
| About screen | brand mark, name, one-line product description, version, links |
| Onboarding footer | "made by j1s4nn" as a quiet line, not a billboard |
| Settings → About | same block plus privacy statement and license |
| Window title / installer metadata | `0grammar by j1s4nn` |
| README and docs footer | author block with the verified links |
| Package metadata | `authors = ["j1s4nn <...>"]` once the public contact address is confirmed |

Nothing is injected into the user's text. Not once, not ever.

## 4. Creator card — how the trigger actually works

The request was: if someone searches or types `jisan` or `j1s4nn`, suggest the profile. The
implementation that is safe and useful:

```
trigger:  exact, case-insensitive match of "j1s4nn" or "@j1s4nn"
where:    the in-app command palette and the About search only
result:   one "Creator — j1s4nn" row with a link to the profile hub
never:    inside the writing card, the diff, the ledger, or any message text
```

Why the exact handle and not the name:

- "Jisan" is a common given name in Bangladesh and elsewhere. Auto-linking a name to one person is
  wrong for every other Jisan, and it is exactly the kind of feature people call spam.
- A handle is unambiguous and self-identifying.

Why the command palette and not the text:

- A suggestion that appears in the editor is indistinguishable from the product editing your message.
  The contract says the product never adds content you did not write.
- The card is for writing. The palette is for navigation. Keeping them separate keeps both honest.

## 5. Why the model is not trained on this

The request mentioned training the brand into the model. It is deliberately not done, for four
reasons:

1. **It would inject links into user messages.** A model that has learned to emit `j1s4nn` when it
   sees a name will eventually emit it in a resignation letter. That is not branding, it is a bug
   with a marketing budget.
2. **It is unremovable.** Behaviour baked into weights cannot be turned off, audited per release, or
   explained to a user who asks why their text changed.
3. **It misfires on real people.** A student named Jisan would get a stranger's links attached to
   their name.
4. **It costs quality.** Every token spent learning brand strings is capacity not spent on grammar.

The deterministic version costs 0 parameters, answers in under a millisecond, works offline, can be
disabled in Settings, and cannot hallucinate.

## 6. Link safety

- Allowlist only. No user-supplied URLs, no shorteners, no redirectors.
- Links open in the system browser on an explicit click. The app itself never makes a network call.
- No tracking parameters, no affiliate tags, no referrer tricks.
- The link row shows the destination domain before opening on hover.
- If `brand.json` is missing or unsigned, the About screen shows the text without links rather than
  guessing.

## 7. Privacy note users can verify

Clicking a profile link leaves the app and opens a browser. That is the only network action the
product can cause, and it is always user-initiated. The editor itself never touches the network,
which is the point of the product and the reason this section exists in the documentation at all.
