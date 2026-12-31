-- Kanti Tiny for OBS Studio: reads chat, alerts or anything you type, on your stream.
-- The voice is in the folder "native" next to this file. It speaks inside OBS: no other program, no account.
local obs = obslua
local ffi = require("ffi")

ffi.cdef [[
int kanti_init(void);
int kanti_say_wav_file(const char *text, uint32_t seed, const char *path);
]]

local HERE = script_path()
local SOURCE = "Kanti voice"
local voice, problem
local queue, seen, wav_number = {}, nil, 0
local cfg = { file = "", names = true, text = "", volume = 100, most = 200 }
local hotkeys = {}

local function load_voice()
  if voice then return voice end
  local name = ({
    Windows = "windows-x86_64/kanti.dll",
    OSX = ffi.arch == "arm64" and "darwin-arm64/libkanti.dylib" or "darwin-x86_64/libkanti.dylib",
    Linux = ffi.arch == "arm64" and "linux-aarch64/libkanti.so" or "linux-x86_64/libkanti.so",
  })[ffi.os]
  local ok, lib = pcall(ffi.load, HERE .. "native/" .. name)
  if not ok then error("the voice is missing: keep the folder 'native' next to kanti_obs.lua (" .. tostring(lib) .. ")") end
  lib.kanti_init()
  voice = lib
  return voice
end

-- The sound goes into a normal media source, so it has its own fader, filters and monitoring in OBS.
local function media_source()
  local source = obs.obs_get_source_by_name(SOURCE)
  if source then return source end
  local settings = obs.obs_data_create()
  obs.obs_data_set_bool(settings, "is_local_file", true)
  source = obs.obs_source_create("ffmpeg_source", SOURCE, settings, nil)
  obs.obs_data_release(settings)
  local current = obs.obs_frontend_get_current_scene()
  if current then
    obs.obs_scene_add(obs.obs_scene_from_source(current), source)
    obs.obs_source_release(current)
  end
  return source
end

local function temp_wav()
  wav_number = (wav_number + 1) % 4 -- OBS may still hold the last file open
  local dir = os.getenv("TEMP") or os.getenv("TMPDIR") or "/tmp"
  return dir .. "/kanti-obs-" .. wav_number .. ".wav"
end

-- "Ana: hello https://..." is read as "Ana says hello link".
local function tidy(line)
  local s = line:gsub("%c", " "):gsub("https?://%S+", "link"):gsub("%s+", " "):match("^%s*(.-)%s*$")
  local n
  repeat s, n = s:gsub("([%a%p])%1%1", "%1%1") until n == 0 -- "looooool" is "lool", 1000 stays 1000
  if cfg.names then s = s:gsub("^([%w_%-]+):%s+", "%1 says, ") else s = s:gsub("^[%w_%-]+:%s+", "") end
  if #s > cfg.most then s = s:sub(1, cfg.most):gsub("%s+%S*$", "") end
  return s
end

local function busy()
  local source = obs.obs_get_source_by_name(SOURCE)
  if not source then return false end
  local state = obs.obs_source_media_get_state(source)
  obs.obs_source_release(source)
  return state == obs.OBS_MEDIA_STATE_PLAYING or state == obs.OBS_MEDIA_STATE_OPENING or state == obs.OBS_MEDIA_STATE_BUFFERING
end

local function next_line()
  if #queue == 0 or busy() then return end
  local text = table.remove(queue, 1)
  local ok, err = pcall(function()
    local path = temp_wav()
    local n = load_voice().kanti_say_wav_file(text, 0x5EED1234, path)
    if n <= 0 then error("could not speak this line (" .. tonumber(n) .. "): " .. text) end
    local source = media_source()
    local settings = obs.obs_source_get_settings(source)
    obs.obs_data_set_string(settings, "local_file", path)
    obs.obs_source_update(source, settings)
    obs.obs_data_release(settings)
    obs.obs_source_media_restart(source)
    obs.obs_source_release(source)
    obs.script_log(obs.LOG_INFO, "says: " .. text)
  end)
  if not ok and err ~= problem then
    problem = err
    obs.script_log(obs.LOG_WARNING, tostring(err)) -- opens the script log for the person
  end
end

local function say(text)
  local s = tidy(text or "")
  if s:find("%w") and #queue < 50 then queue[#queue + 1] = s end
end

local function stop()
  queue = {}
  local source = obs.obs_get_source_by_name(SOURCE)
  if source then
    obs.obs_source_media_stop(source)
    obs.obs_source_release(source)
  end
end

-- New lines at the end of the file. What was there before OBS started is not read again.
local function watch()
  if cfg.file ~= "" then
    local f = io.open(cfg.file, "rb")
    if f then
      local size = f:seek("end")
      if not seen then seen = size end
      if size < seen then seen = 0 end
      if size > seen then
        f:seek("set", seen)
        local new = f:read("*a")
        local whole = new:match("^.*\n") -- a line without its end is still being written
        if whole then
          seen = seen + #whole
          for line in whole:gmatch("[^\r\n]+") do say(line) end
        end
      end
      f:close()
    end
  end
  next_line()
end

function script_description()
  return [[<h3>Kanti Tiny</h3>
<p>Your chat, your alerts, or a line you type: spoken on your stream by a small offline voice.</p>
<p>The sound comes from the source <b>Kanti voice</b>, which appears in your scene by itself.</p>
<p><a href="https://kantiai.com/?utm_source=obs&utm_medium=listing">Hear the voice</a></p>]]
end

function script_properties()
  local p = obs.obs_properties_create()
  obs.obs_properties_add_text(p, "text", "Say this", obs.OBS_TEXT_DEFAULT)
  obs.obs_properties_add_button(p, "say", "Say it", function() say(cfg.text) return false end)
  obs.obs_properties_add_button(p, "stop", "Stop", function() stop() return false end)
  obs.obs_properties_add_path(p, "file", "Read new lines of this file", obs.OBS_PATH_FILE, "Text (*.txt *.log);;All (*.*)", nil)
  obs.obs_properties_add_bool(p, "names", "Say who wrote it (\"Ana: hello\")")
  obs.obs_properties_add_int(p, "most", "Longest message, in letters", 20, 1000, 10)
  return p
end

function script_defaults(settings)
  obs.obs_data_set_default_string(settings, "text", "Welcome to the stream.")
  obs.obs_data_set_default_bool(settings, "names", true)
  obs.obs_data_set_default_int(settings, "most", 200)
end

function script_update(settings)
  local file = obs.obs_data_get_string(settings, "file")
  if file ~= cfg.file then cfg.file, seen = file, nil end
  cfg.text = obs.obs_data_get_string(settings, "text")
  cfg.names = obs.obs_data_get_bool(settings, "names")
  cfg.most = obs.obs_data_get_int(settings, "most")
end

function script_load(settings)
  for id, item in pairs({ kanti_say = { "Kanti: say the line", function() say(cfg.text) end }, kanti_stop = { "Kanti: stop", stop } }) do
    hotkeys[id] = obs.obs_hotkey_register_frontend(id, item[1], function(pressed) if pressed then item[2]() end end)
    local saved = obs.obs_data_get_array(settings, id)
    obs.obs_hotkey_load(hotkeys[id], saved)
    obs.obs_data_array_release(saved)
  end
  obs.timer_add(watch, 300)
end

function script_save(settings)
  for id, key in pairs(hotkeys) do
    local saved = obs.obs_hotkey_save(key)
    obs.obs_data_set_array(settings, id, saved)
    obs.obs_data_array_release(saved)
  end
end
