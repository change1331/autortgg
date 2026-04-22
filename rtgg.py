import obspython as obs
import urllib.request
import urllib.error
import json
name			= ""
discriminator	= 0
interval    	= 60
source_name 	= ""
rtgg = "https://racetime.gg"

# ------------------------------------------------------------
def get_url(url):
	try:
		req = urllib.request.Request(url)
		req.add_header('User-Agent', 'rtgg autoroom/0.1 (Contact: aj.k.adamson@gmail.com)')
		with urllib.request.urlopen(req) as response:
			data = response.read()
			text = data.decode('utf-8')

	except urllib.error.URLError as err:
		return None
	return text

def get_currace(j):
	races = j["current_races"]
	numraces = len(races)
	if numraces == 0:
		return 0, ""
	
	for r in races:
		racers = get_user(rtgg + r["data_url"])
		if racers != 0:
			return racers, rtgg + r["url"]
	
	return 0, ""

def get_user(url):
	t = get_url(url)
	j = json.loads(t)
	entrants = j["entrants"]
	if len(entrants) == 0:
		return 0
	
	for e in entrants:
		u = e["user"]
		s = e["status"]
		d = s["value"]
		if u["name"] == name and u["discriminator"] == str(discriminator) and d != "done":
			return len(entrants)
	return 0

def update_text():
	global name
	global discriminator
	global interval
	global source_name

	source = obs.obs_get_source_by_name(source_name)
	if source is None:
		return

	t = get_url("https://racetime.gg/user/search?name="+name+"&discriminator="+str(discriminator))
	if t is None or t == "":
		obs.obs_source_release(source)
		return
	
	j = json.loads(t)
	res = j["results"]
	if len(res) == 0:
		obs.obs_source_release(source)
		return

	t = get_url("https://racetime.gg/smr/data")
	if t is None or t == "":
		obs.obs_source_release(source)
		return
	
	j = json.loads(t)
	if j is None or j == "":
		obs.obs_source_release(source)
		return
	
	racers, url = get_currace(j)
	if racers == 0 or url == "":
		obs.obs_source_release(source)
		return

	settings = obs.obs_data_create()
	obs.obs_data_set_string(settings, "url", url)
	obs.obs_source_update(source, settings)
	obs.obs_data_release(settings)
	obs.obs_source_release(source)

def refresh_pressed(props, prop):
	update_text()

# ------------------------------------------------------------

def script_description():
	return "Auto-update racetime.gg url"

def script_update(settings):
	global name
	global discriminator
	global interval
	global source_name

	obs.timer_remove(update_text)

	name         = obs.obs_data_get_string(settings, "name")
	discriminator    = obs.obs_data_get_int(settings, "discriminator")
	interval    = obs.obs_data_get_int(settings, "interval")
	source_name = obs.obs_data_get_string(settings, "source")

	if source_name != "":
		obs.timer_add(update_text, interval * 1000)

def script_defaults(settings):
	obs.obs_data_set_default_int(settings, "interval", 60)

def script_properties():
	props = obs.obs_properties_create()

	obs.obs_properties_add_text(props, "name", "Name", obs.OBS_TEXT_DEFAULT)
	obs.obs_properties_add_int(props, "discriminator", "Discriminator", 0, 9999, 1)
	obs.obs_properties_add_int(props, "interval", "Update Interval (seconds)", 60, 600, 1)

	p = obs.obs_properties_add_list(props, "source", "Browser Source", obs.OBS_COMBO_TYPE_EDITABLE, obs.OBS_COMBO_FORMAT_STRING)
	sources = obs.obs_enum_sources()
	if sources is not None:
		for source in sources:
			source_id = obs.obs_source_get_unversioned_id(source)
			if source_id == "browser_source":
				name = obs.obs_source_get_name(source)
				obs.obs_property_list_add_string(p, name, name)

	obs.source_list_release(sources)
	obs.obs_properties_add_button(props, "button", "Refresh", refresh_pressed)
	return props
