extends RefCounted
## Pengaturan pemain (docs/decisions.md no. 28): volume musik dan efek, layar penuh, dan
## tingkat kesulitan komputer. Disimpan di user://pengaturan.cfg.

const PATH := "user://pengaturan.cfg"
const LEVELS := ["MUDAH", "SEDANG", "SULIT"]
## Baris menu pengaturan, urutannya sama dengan step().
const ROWS := ["Volume musik", "Volume efek", "Layar penuh", "Kesulitan komputer"]

## Volume 0 sampai 10.
static var music := 7
static var sfx := 8
static var fullscreen := false
## 0 mudah, 1 sedang, 2 sulit.
static var cpu_level := 1


static func load_saved(window: Window) -> void:
	var cfg := ConfigFile.new()
	if cfg.load(PATH) == OK:
		music = clampi(cfg.get_value("audio", "music", music), 0, 10)
		sfx = clampi(cfg.get_value("audio", "sfx", sfx), 0, 10)
		fullscreen = cfg.get_value("video", "fullscreen", fullscreen)
		cpu_level = clampi(cfg.get_value("game", "cpu_level", cpu_level), 0, LEVELS.size() - 1)
	apply(window)


## Ubah satu baris ke kiri (-1) atau kanan (+1), terapkan, lalu simpan.
static func step(row: int, delta: int, window: Window) -> void:
	match row:
		0:
			music = clampi(music + delta, 0, 10)
		1:
			sfx = clampi(sfx + delta, 0, 10)
		2:
			fullscreen = not fullscreen
		3:
			cpu_level = posmod(cpu_level + delta, LEVELS.size())
	apply(window)
	save()


static func value_text(row: int) -> String:
	match row:
		0:
			return "%d" % music
		1:
			return "%d" % sfx
		2:
			return "YA" if fullscreen else "TIDAK"
	return LEVELS[cpu_level]


static func save() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("audio", "music", music)
	cfg.set_value("audio", "sfx", sfx)
	cfg.set_value("video", "fullscreen", fullscreen)
	cfg.set_value("game", "cpu_level", cpu_level)
	cfg.save(PATH)


static func apply(window: Window) -> void:
	_bus(&"Musik", music)
	_bus(&"Efek", sfx)
	var mode := Window.MODE_FULLSCREEN if fullscreen else Window.MODE_WINDOWED
	if window.mode != mode:
		window.mode = mode


static func _bus(bus_name: StringName, volume: int) -> void:
	var i := AudioServer.get_bus_index(bus_name)
	if i == -1:
		AudioServer.add_bus()
		i = AudioServer.bus_count - 1
		AudioServer.set_bus_name(i, bus_name)
	AudioServer.set_bus_mute(i, volume == 0)
	AudioServer.set_bus_volume_db(i, linear_to_db(volume / 10.0))
