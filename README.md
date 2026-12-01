# DEPRECATED

Project moved to [Personal git instance](https://git.pecnik.dev/FLeWz/gen-commit-changelog.nvim.git).

# Generate git changelog

Requires python and git.

Gets all commits and short hashes between changes.

"Yocto" is a custom integration.

"Hash" is between latest merge and HEAD.

"Tags" is between latest tag and previous tag.

### Usage

It registers commands:

`:GenCommitChangelogYocto` and mapping in normal mode to `<leader>gpy`

`:GenCommitChangelogHash` and mapping in normal mode to `<leader>gph`

`:GenCommitChangelogTags` and mapping in normal mode to `<leader>gpt`

## Lazyvim
```lua
return {
    'FLeWz/gen-commit-changelog.nvim',
    version = false,
    config = function()
        require('gen-commit-changelog')
    end,
}
```
