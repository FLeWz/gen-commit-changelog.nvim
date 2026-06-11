local M = {}

local function get_script_path()
	local lua_source  = debug.getinfo(1, "S").source
	local lua_path    = lua_source:sub(2)
	local lua_dir     = vim.fn.fnamemodify(lua_path, ':h')
	local script_path = lua_dir .. '/../../python/gen-commit-changelog.py'
	-- Resolve any relative parts (../) to an absolute path
	return vim.fn.fnamemodify(script_path, ':p')
end

local function git_cmd(cmd)
	return vim.fn.systemlist(cmd)[1]
end

local function build_args_yocto()
	return {}
end

local function build_args_hash()
	local head = git_cmd("git rev-parse HEAD")
	local merge = git_cmd("git log --merges -n 1 --pretty=%H")

	return { merge, head }
end

local function build_args_tags()
	local new_tag = git_cmd("git describe --tags --abbrev=0")
	local old_tag = git_cmd("git describe --tags $(git rev-list --tags --skip=1 --max-count=1)")

	return { "--tags", old_tag, new_tag }
end

function M.run_python_script(mode)
	local script = get_script_path()
	local cwd = vim.fn.getcwd()
	local output_buf = {}
	local args = {}

	if mode == "yocto" then
		args = build_args_yocto()
	elseif mode == "hash" then
		args = build_args_hash()
	elseif mode == "tags" then
		args = build_args_tags()
	else
		vim.notify("Invalid mode, available: yocto | hash | tags", vim.log.levels.ERROR)
		return
	end

	local cmd = vim.list_extend({ 'python3', script }, args)

	vim.fn.jobstart(cmd, {
		cwd = cwd,
		stdout_buffered = true,
		stderr_buffered = true,
		on_stdout = function(_, data, _)
			if data then
				for _, line in ipairs(data) do
					table.insert(output_buf, line)
				end
			end
		end,
		on_stderr = function(_, data, _)
			if data then
				for _, line in ipairs(data) do
					table.insert(output_buf, line)
				end
			end
		end,
		on_exit = function(_, code, _)
			if code ~= 0 then
				vim.api.nvim_err_writeln('[GenCommitChangelog] Python script exited with code ' .. code)
			else
				local full_output = table.concat(output_buf, "\n")
				vim.notify(full_output, vim.log.levels.INFO, { title = "GenCommitChangelog", timeout = 10000 })
			end
		end,
	})
end

vim.api.nvim_create_user_command('GenCommitChangelogYocto', function()
	M.run_python_script("yocto")
end, {})

vim.api.nvim_create_user_command('GenCommitChangelogHash', function()
	M.run_python_script("hash")
end, {})

vim.api.nvim_create_user_command('GenCommitChangelogTags', function()
	M.run_python_script("tags")
end, {})

vim.api.nvim_set_keymap('n', '<leader>gpy', ':GenCommitChangelogYocto<CR>',
	{ noremap = true, silent = true, desc = 'Generate commit changelog for yocto [merge..HEAD]' })

vim.api.nvim_set_keymap('n', '<leader>gph', ':GenCommitChangelogHash<CR>',
	{ noremap = true, silent = true, desc = 'Generate commit changelog for [merge..HEAD]' })

vim.api.nvim_set_keymap('n', '<leader>gpt', ':GenCommitChangelogTags<CR>',
	{ noremap = true, silent = true, desc = 'Generate commit changelog for [tag..tag-1]' })

return M
