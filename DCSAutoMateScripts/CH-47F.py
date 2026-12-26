# Return a Dictionary of script data.  The 'scripts' key is a list of scripts that users will be selecting from.  Each script has an associated 'function', which is the name of the function in this file that will be called to generate the command sequence, and a dictionary of 'vars' that the user will be prompted to choose from before running the script, and will be passed into the sequence generating function.
def getScriptData():
	return {
		'moduleName': 'CH-47Fbl1',
		'scripts': [
			{
				'name': 'Cold Start',
				'function': 'ColdStart',
				'vars': {
					'time': {
						'label': 'Time',
						'options': {
							'day': 'Day',
							'night': 'Night',
						},
					},
				},
			},
			{
				'name': 'Hot Start',
				'function': 'HotStart',
				'vars': {
					'time': {
						'label': 'Time',
						'options': {
							'day': 'Day',
							'night': 'Night',
						},
					},
				},
			},
			{
				'name': 'Shutdown',
				'function': 'Shutdown',
				'vars': {},
			},
			#{
			#	'name': 'Test',
			#	'function': 'Test',
			#	'vars': {
			#		'time': {
			#			'label': 'Time',
			#			'options': {
			#				'day': 'Day',
			#				'night': 'Night',
			#			},
			#		},
			#	},
			#},
		],
	}


def getInfo():
	return ''

def Test(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3

	pushSeqCmd = helper.makePushSeqCmd(seq)

	# Test code here...
	pushSeqCmd(0, '', '', "Running Test sequence")

	return seq


###############################################################################
###############################################################################
# Fork rework (user, 2026-12-25): a quicker start that follows the DCS: CH-47F guide's order (pp. 80-83), all lights, countermeasures armed in BYPASS, and the waypoints up on the HSD and both CDUs.
# The waits for the engines and rotor watch NG and NR on the copilot inboard MFD, which comes up on POWER TRAIN and is left there.
# If that page can't be read, the fixed times this script always used are kept.

# Read-only controls from config/customControls/CH-47Fbl1.json
ENGINE_MFD = 'custom.MFD_COPILOT_INBOARD_ELEMENT_IDS'
PILOT_CDU = 'custom.CDU_RIGHT_ELEMENT_IDS'
COPILOT_CDU = 'custom.CDU_LEFT_ELEMENT_IDS'

def logStep(message):
	"""Add a line with the time of day to Saved Games\\DCS\\Logs\\DCSAutoMate-CH-47F.txt, to see afterwards where a start spent its time.  Call after a yield."""
	try:
		import os, time
		with open(os.path.join(os.path.expanduser('~'), 'Saved Games', 'DCS', 'Logs', 'DCSAutoMate-CH-47F.txt'), 'a', encoding='utf-8') as log:
			log.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} {message}\n')
	except OSError:
		pass

def askDcs(query):
	"""One read-only query (T:indicator or Q:device:argument) straight to DCSAutoMate's export script; '' if there is no answer."""
	import socket
	try:
		with socket.create_connection(('127.0.0.1', 7780), 2) as connection:
			connection.settimeout(2)
			connection.sendall(f'{query}\n'.encode())
			reply = b''
			while not reply.endswith(b'\n'):
				part = connection.recv(65536)
				if not part:
					return ''
				reply += part
		return reply.decode('utf-8', 'replace').strip()
	except OSError:
		return ''

def apuReady():
	"""True if the APU RDY light (argument 563) is lit; it reads about 0.6 then and 0 when out."""
	try:
		return float(askDcs('Q:0:563').rsplit(':', 1)[-1]) > 0.1
	except ValueError:
		return False

def readPage(helper, control):
	"""{element name: text} of the display page shown, spaces and line breaks taken out of the text; {} if it couldn't be read.  Call after a yield."""
	for _ in range(2): # DCS now and then misses a query, so ask twice.
		dump = helper.read(control, default='')
		page = {}
		for chunk in (dump if isinstance(dump, str) else '').split(';'):
			ordinal, separator, rest = chunk.partition('=')
			name, bar, value = rest.partition('|')
			if separator and bar:
				page[name.strip()] = ''.join(value.split())
		if page:
			return page
	return {}

def readNumber(helper, element):
	"""A number on the POWER TRAIN page, e.g. NG; None if it isn't shown."""
	try:
		return float(readPage(helper, ENGINE_MFD).get(element, ''))
	except ValueError:
		return None

def waitForNumber(pushSeqCmd, helper, element, target, label, fixedTime, limit, floor=None):
	"""Wait until a POWER TRAIN number reaches target.  True = it did, False = it was shown but didn't get there within limit seconds,
	None = never shown, so fixedTime seconds were waited instead.  Also False as soon as it reads below floor twice running.  A generator: use yield from."""
	pushSeqCmd(0, 'scriptText', f'Waiting for {label}...')
	waited = 0
	shown = False
	low = 0
	while True:
		yield # Run everything queued so far, then look.
		value = readNumber(helper, element)
		logStep(f'{label}: {"not shown" if value is None else value}')
		if value is not None:
			shown = True
			if value >= target:
				return True
			low = low + 1 if floor is not None and value < floor else 0
			if low >= 2:
				return False
		if not shown and waited >= fixedTime:
			return None
		if waited >= limit:
			return False
		pushSeqCmd(1, '', '', f'Waiting for {label}, now {"not shown" if value is None else value}')
		waited += 1

def pushPress(pushSeqCmd, dt, control, msg=''):
	pushSeqCmd(dt, control, 1, msg) # Press
	pushSeqCmd(dt, control, 0) # Release

def pushMfdPower(pushSeqCmd, dt, vars):
	mode = 2 if vars['time'] == 'day' else 1 # 0 = OFF, 1 = NVG, 2 = NORM
	pushSeqCmd(dt, 'MFD_PILOT_INBOARD.MFD-PL-PWR-902', mode)
	pushSeqCmd(dt, 'MFD_PILOT_OUTBOARD.MFD-PR-PWR-938', mode)
	pushSeqCmd(dt, 'MFD_COPILOT_INBOARD.MFD-CR-PWR-830', mode)
	pushSeqCmd(dt, 'MFD_COPILOT_OUTBOARD.MFD-CL-PWR-794', mode)
	pushSeqCmd(dt, 'MFD_CENTER.MFD-CTR-PWR-866', mode)

def pushLights(pushSeqCmd, dt, vars):
	day = vars['time'] == 'day'

	# Exterior lights.  ANTI COL is BOTH IR day and night (user, 2026-12-25).  The rest: day visible, night infrared with the position lights dim.
	# Positions are from the module's own keybinds.
	pushSeqCmd(dt, 'OVERHEAD_CONSOLE.OCLP_IR_PATTERN', 0) # ANTI COL IR FLASH PATT knob ... 1 (0-4 = pattern 1-5)
	pushSeqCmd(dt, 'OVERHEAD_CONSOLE.OCLP_IR_DIMMER', 1.0) # ANTI COL IR INTEN knob ... MAX
	pushSeqCmd(dt, 'OVERHEAD_CONSOLE.OCLP_ANTICOL_MODE', 3) # 0 = OFF, 1 = TOP IR, 2 = LWR IR, 3 = BOTH IR, 4 = TOP FAA, 5 = LWR FAA, 6 = BOTH FAA
	pushSeqCmd(dt, 'OVERHEAD_CONSOLE.OCLP_FORM_DIMMER', 1.0) # FORM knob ... MAX
	pushSeqCmd(dt, 'OVERHEAD_CONSOLE.OCLP_FORM_MODE', 1) # 0 = FLASH, 1 = STDY
	pushSeqCmd(dt, 'OVERHEAD_CONSOLE.OCLP_FORM', 2 if day else 0) # 0 = NVG, 1 = OFF, 2 = NORM
	pushSeqCmd(dt, 'OVERHEAD_CONSOLE.OCLP_POSN_MODE', 1) # 0 = FLASH, 1 = STDY
	pushSeqCmd(dt, 'OVERHEAD_CONSOLE.OCLP_POSN', 2 if day else 0) # 0 = DIM, 1 = OFF, 2 = BRT

	# Interior lights
	pushSeqCmd(dt, 'OVERHEAD_CONSOLE.OCLP_MODE', 0 if day else 1) # MODE SEL ... 0 = DAY, 1 = NIGHT, 2 = NVG (NVG would also limit the MFDs and CDUs)
	pushSeqCmd(dt, 'OVERHEAD_CONSOLE.OCLP_EMER', 2) # EMER EXIT ... 0 = DISARM, 1 = TEST, 2 = ARM
	pushSeqCmd(dt, 'OVERHEAD_CONSOLE.OCLP_DOME', 1) # 0 = WHT, 1 = OFF, 2 = NVG
	panel = 1.0 if day else 0.4
	for knob in (
		'OVERHEAD_CONSOLE.OCLP_CONSOLE_DIMMER', # CTR CSL
		'OVERHEAD_CONSOLE.OCLP_STICK_DIMMER', # STICK POS
		'OVERHEAD_CONSOLE.OCLP_CTR_DIMMER', # CTR INST
		'OVERHEAD_CONSOLE.OCLP_PLT_DIMMER', # PLT INST
		'OVERHEAD_CONSOLE.OCLP_CPLT_DIMMER', # CPLT INST
		'OVERHEAD_CONSOLE.OCLP_OVHD_DIMMER', # OVHD CSL
		'TERTIARY_REFLECTS.COMPASS_KNOB',
	):
		pushSeqCmd(dt, knob, panel)
	keys = 1.0 if day else 0.6
	pushSeqCmd(dt, 'CANTED_CONSOLE.CDU_1_DIMMER', keys) # CDU keyboard lights, not the screen
	pushSeqCmd(dt, 'CANTED_CONSOLE.CDU_2_DIMMER', keys)
	# Displays with a knob: lowest at night (user, 2026-12-25).  The MFDs and CDU screens have rockers and keys instead, see dimDisplays.
	pushSeqCmd(dt, 'CANTED_CONSOLE.RWR_BRIL_KNOB', 1.0 if day else 0.0)
	pushSeqCmd(dt, 'CANTED_CONSOLE.MAIN_RALT_DIMMER', 1.0 if day else 0.0)
	if not day:
		pushSeqCmd(dt, 'TERTIARY_REFLECTS.M880_DIM', 0.0) # Clock

# Night: all five MFDs and both CDU screens to their lowest brightness (user, 2026-12-25).  Needs them powered and booted.  A generator: use yield from.
# The MFD BK LT rockers go straight to DCSAutoMate's export script, because letting go of one is a command of its own (Button_42), which the
# control map doesn't have.  It isn't known whether they dim per press or while held, so they are pressed 20 times and then held for 3 seconds.
def dimDisplays(pushSeqCmd):
	missed = []
	def rockers(command, value):
		for device in (5, 6, 7, 8, 9): # the five MFDs
			if not askDcs(f'C:{device}:{command}:{value}').startswith('OK'):
				missed.append(device)
	cduKeys = ('CDU_RIGHT.CDU-RIGHT-KEY-DIM-437', 'CDU_LEFT.CDU-LEFT-KEY-DIM-362')
	yield
	try:
		for _ in range(20):
			rockers(3041, -1) # BK LT BRT ... down
			for key in cduKeys:
				pushSeqCmd(0, key, 1, 'MFDs and CDUs ... dim')
			pushSeqCmd(0.1, '', '')
			yield
			rockers(3042, 0) # BK LT BRT ... released
			for key in cduKeys:
				pushSeqCmd(0, key, 0)
			pushSeqCmd(0.1, '', '')
			yield
		rockers(3041, -1)
		pushSeqCmd(3, '', '', 'Holding the MFD brightness rockers down')
		yield
	finally: # also if the script is stopped here, so no rocker stays held
		rockers(3042, 0)
	logStep(f'Displays dimmed, MFD commands without an answer: {len(missed)}')
	if missed:
		pushSeqCmd(0, 'scriptText', 'Check the brightness of the MFDs, not all dim commands were confirmed.')

# Countermeasures armed, but with the switch in BYPASS (user, 2026-12-25).  BYPASS goes first, so the system is never armed in NORMAL.
def pushCountermeasures(pushSeqCmd, dt):
	pushSeqCmd(dt, 'AN_ALE47.ASE_BYPASS1', 1) # 0 = NORMAL, 1 = BYPASS
	pushSeqCmd(dt, 'AN_ALE47.ASE_VOL', 0.5) # RWR VOL
	pushSeqCmd(dt, 'AN_ALE47.ASE_ARM', 1) # 0 = SAFE, 1 = ARM

# The CDU POWER page keys are toggles, so each system is pressed only if the page says it is OFF.  A generator: use yield from.
def setCduPower(pushSeqCmd, helper, dt, cold):
	pushPress(pushSeqCmd, dt, 'CDU_RIGHT.CDU-RIGHT-KEY-420', 'Pilot CDU ... INDEX page')
	pushPress(pushSeqCmd, dt, 'CDU_RIGHT.CDU-RIGHT-LSK-L1-424', 'Pilot CDU ... POWER page')
	pushSeqCmd(0.5, '', '', 'Reading the CDU POWER page')
	yield
	page = readPage(helper, PILOT_CDU)
	readable = 'pg_title_POWER' in page
	for key, off, name, pressBlind in (
		('CDU_RIGHT.CDU-RIGHT-LSK-L3-426', 'RWR_power_OFF', 'RWR', cold),
		('CDU_RIGHT.CDU-RIGHT-LSK-R6-435', 'ATIRCM_CMWS_OFF', 'ATIRCM/CMWS', cold),
		('CDU_RIGHT.CDU-RIGHT-LSK-L1-424', 'EGI1_power_OFF', 'EGI1', False),
		('CDU_RIGHT.CDU-RIGHT-LSK-R1-430', 'EGI2_power_OFF', 'EGI2', False),
	):
		if off in page if readable else pressBlind:
			pushPress(pushSeqCmd, dt, key, f'{name} ... ON')
	if not readable and not cold:
		pushSeqCmd(0, 'scriptText', "Couldn't read the CDU POWER page.  Check that RWR and CMWS are ON.")

# Indicator numbers of the MFDs, for readMfd
PILOT_INBOARD_MFD = 9
CENTER_MFD = 8

def readMfd(indicator):
	"""[(element name, text)] for everything drawn on an MFD, elements without text included; [] if it couldn't be read.  Call after a yield.

	Asks DCS itself (the export script's read-only T query), because the custom controls leave out elements without text, and the frame around
	an overlay that is on is one of those.
	"""
	import json, re
	try:
		text = json.loads(askDcs(f'T:{indicator}').split(':', 2)[2]) or ''
	except (ValueError, IndexError):
		return []
	elements = []
	for block in re.split(r'-{20,}\n', text):
		lines = [line for line in block.split('\n') if line not in ('', '}', 'children are {')]
		if lines:
			elements.append((lines[0], ''.join(''.join(lines[1:]).split())))
	return elements

def pressUntil(pushSeqCmd, dt, indicator, key, isSet, what, tries):
	"""Press an MFD key until isSet(readMfd elements) is true.  Returns True if it ended up so; False if not, or if the MFD can't be read (then nothing is pressed).
	A generator: use yield from."""
	for attempt in range(tries + 1):
		yield # Run everything queued so far, then look.
		page = readMfd(indicator) or readMfd(indicator)
		if not page:
			return False
		if isSet(page):
			return True
		if attempt < tries:
			pushPress(pushSeqCmd, dt, key, what)
			pushSeqCmd(0.3, '', '', 'Give the MFD time to draw')
	return False

def hasElement(*parts):
	"""A test for pressUntil: some element's name contains all these parts."""
	return lambda page: any(all(part in name for part in parts) for name, _ in page)

# Mission Editor waypoints are already in the active flight plan; this puts them on show.  A generator: use yield from.
# Pilot inboard MFD (user, 2026-12-25): full screen, HSDH, flight plan overlay on, CDI on the flight plan, digital map on.
def showWaypoints(pushSeqCmd, helper, dt):
	# FPLN page on both CDUs
	yield
	for control, key in ((PILOT_CDU, 'CDU_RIGHT.CDU-RIGHT-KEY-418'), (COPILOT_CDU, 'CDU_LEFT.CDU-LEFT-KEY-343')):
		if 'pg_title_FPLN' not in readPage(helper, control):
			pushPress(pushSeqCmd, dt, key, 'CDU ... FPLN page')

	missed = []
	def setMfd(key, isSet, what, tries):
		done = yield from pressUntil(pushSeqCmd, dt, PILOT_INBOARD_MFD, f'MFD_PILOT_INBOARD.MFD-PL-KEY-{key}', isSet, f'Pilot inboard MFD ... {what}', tries)
		if not done:
			missed.append(what)
		return done

	# HSDH comes last: after the 2026-12-25 run, which put the map on last, the MFD was found on the plain HSD.
	# B6 shows FULL or HALF, whichever is set.
	yield from setMfd('B6-927', hasElement('Lbl_FULL_text'), 'FULL', 2)
	yield from setMfd('B1-922', lambda page: hasElement('HSD_MAIN_visHolder')(page) or hasElement('HSD_HOVER_visHolder')(page), 'HSD', 4)
	# B2 shows OFF or MAP, whichever is set.
	mapOn = lambda page: any('_22_Lbl_OFF' in name and text == 'MAP' for name, text in page)
	yield from setMfd('B2-923', mapOn, 'digital map on', 2)
	# OVLY 1 menu.  Option numbers are the module's own key numbers: 31 = L2, 10 = R3.  FPLN has a frame around it when it is on.
	opened = yield from setMfd('B4-925', hasElement('menu_OVLY_1', 'option_31'), 'OVLY 1', 3)
	if opened:
		yield from setMfd('L2-930', hasElement('menu_OVLY_1', 'option_31', 'border'), 'OVLY FPLN on', 2)
		yield from setMfd('R3-915', lambda page: any('option_10' in name and text == 'CDIFPLN' for name, text in page), 'CDI FPLN', 6)
		yield from setMfd('B4-925', lambda page: not hasElement('menu_OVLY', 'option_')(page), 'OVLY closed', 3)
	# B1 steps through HSD, HSDH and HSD OFF.
	yield from setMfd('B1-922', hasElement('Lbl_HSDH_HOV'), 'HSDH', 4)
	page = readMfd(PILOT_INBOARD_MFD)
	if page and not mapOn(page):
		missed.append('digital map on the HSDH')
	logStep(f'Pilot inboard MFD: {[text for name, text in page if "_23_Lbl" in name or "_22_Lbl" in name or "_18_Lbl" in name]}, not confirmed: {missed}')
	if missed:
		pushSeqCmd(0, 'scriptText', f'Check the pilot inboard MFD, not confirmed: {", ".join(missed)}.')

# The last steps of both starts (user, 2026-12-25): the center MFD on POWER TRAIN, then ACK pressed 10 times quickly to clear the warnings.  A generator: use yield from.
def finishStart(pushSeqCmd, dt):
	# INST switches between POWER TRAIN and FUEL.
	done = yield from pressUntil(pushSeqCmd, dt, CENTER_MFD, 'MFD_CENTER.MFD-CTR-KEY-T6-875', hasElement('pwrTrainPageTitle'), 'Center MFD ... INST', 3)
	if not done:
		pushSeqCmd(0, 'scriptText', 'Check that the center MFD shows POWER TRAIN.')
	for _ in range(10):
		pushPress(pushSeqCmd, 0.05, 'MFD_PILOT_INBOARD.MFD-PL-KEY-B7-928', 'Pilot inboard MFD ... ACK')
	yield
	logStep('Finished')

ENG_LEVERS = {1: 534, 2: 535} # cockpit arguments of the ENG COND levers: 0 = STOP, 0.5188 = GROUND, 1 = FLIGHT
ENG_START = 'OVERHEAD_CONSOLE.OCFC_ENG_START' # 0 = engine 1, 1 = OFF, 2 = engine 2

def timeNow():
	import time
	return time.monotonic()

def startBothEngines(pushSeqCmd, helper, whileSpooling):
	"""The engine start of the CH-47F Chinook Modified Autostart v1.2 (user, 2026-12-25), with its order, lever positions and times.

	Engine 2 is started while engine 1 still spools up, and the levers go to FLIGHT about 43 seconds after ENG START 1, without waiting for idle.
	The start used before waited at GROUND for 53% NG.  In 2 of 3 logged starts an engine hung there at 42% NG and shut down about 50 seconds after
	its start.  So whileSpooling (a generator of other jobs) has to be short: it runs in the 23 seconds between the last start and FLIGHT.
	Returns False if an engine is seen not to start.  A generator: use yield from."""
	for number in (1, 2):
		pushSeqCmd(0.2 if number == 1 else 0, f'OVERHEAD_CONSOLE.OCEC_ENG{number}_arg{ENG_LEVERS[number] + 2}', 1, 'ENG COND levers ... GROUND') # gate
		pushSeqCmd(0, f'OVERHEAD_CONSOLE.OCEC_ENG{number}_arg{ENG_LEVERS[number]}', 0.5)
	pushSeqCmd(5, ENG_START, 0, 'Holding ENG START 1')
	pushSeqCmd(9.8, ENG_START, 2, 'Holding ENG START 2') # straight from engine 1 to engine 2
	pushSeqCmd(10, ENG_START, 1, 'ENG START ... released')
	yield
	released = timeNow()
	logStep(f'ENG START released, NG {readNumber(helper, "txt_NG_valueLeft")} / {readNumber(helper, "txt_NG_valueRight")}')
	yield from whileSpooling
	yield
	while timeNow() - released < 23.1:
		pushSeqCmd(min(1, max(0.1, 23.1 - (timeNow() - released))), '', '', 'Engines spooling up')
		yield

	# Only an engine that is seen standing still gets a start of its own; that is not part of the modified autostart.
	for number, element in ((1, 'txt_NG_valueLeft'), (2, 'txt_NG_valueRight')):
		speed = readNumber(helper, element)
		logStep(f'Before FLIGHT: engine {number} NG {speed}')
		if speed is not None and speed < 10:
			started = yield from startOneEngine(pushSeqCmd, helper, number, element)
			if not started:
				return False

	for step in range(11, 21): # 0.55 to 1.00, both levers together
		for number in (1, 2):
			pushSeqCmd(0.1 if number == 1 else 0, f'OVERHEAD_CONSOLE.OCEC_ENG{number}_arg{ENG_LEVERS[number]}', step / 20, 'ENG COND levers ... FLIGHT')
	for number in (1, 2):
		pushSeqCmd(0.1, f'OVERHEAD_CONSOLE.OCEC_ENG{number}_arg{ENG_LEVERS[number] + 2}', 0) # let go of the gate
	yield
	logStep('Levers at FLIGHT')
	return True

def startOneEngine(pushSeqCmd, helper, number, element):
	"""Start one engine again, with its lever at GROUND, and wait for idle.  Returns False if it is seen not to start.  A generator: use yield from."""
	pushSeqCmd(0, 'scriptText', f'Engine {number} is not running.  Starting it again.')
	logStep(f'Engine {number} is started again')
	pushSeqCmd(1, ENG_START, {1: 0, 2: 2}[number], f'Holding ENG START {number}')
	pushSeqCmd(10, ENG_START, 1)
	idling = yield from waitForNumber(pushSeqCmd, helper, element, 40, f'engine {number} NG 40%', 25, 40, floor=5)
	return idling is not False

def ColdStart(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3 # MFD and CDU keys
	quick = 0.1 # switches and knobs

	pushSeqCmd = helper.makePushSeqCmd(seq)

	def stopStart(reason):
		# The levers are left where they are: this script never cuts off an engine.
		pushSeqCmd(0, 'scriptSpeech', f'{reason} Start stopped.')

	pushSeqCmd(0, '', '', "Running Cold Start sequence")
	pushSeqCmd(dt, 'scriptSpeech', 'Set collective full down.')

	# BATT switch ... ON
	pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCEP_BATT', 1)
	# APU switch ... RUN for 5 seconds, START for 2 seconds, then back to RUN
	pushSeqCmd(dt, 'OVERHEAD_CONSOLE.OCEP_APU', 1) # 0 = OFF, 1 = RUN, 2 = START
	pushSeqCmd(5, 'OVERHEAD_CONSOLE.OCEP_APU', 2)
	pushSeqCmd(2, 'OVERHEAD_CONSOLE.OCEP_APU', 1)

	# The APU takes about 12 seconds to come up to speed.  Set the switches meanwhile and count their time.
	yield
	logStep('Cold Start: APU started')
	before = len(seq)
	pushMfdPower(pushSeqCmd, quick, vars)
	pushLights(pushSeqCmd, quick, vars)
	pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCFC_LOAD', 1) # FADEC LOAD SHARE ... 0 = PTIT, 1 = TRQ
	pushCountermeasures(pushSeqCmd, quick)
	waited = quick * (len(seq) - before)
	while True: # until the light is on, or for the 12 seconds
		yield
		ready = apuReady()
		if ready or waited >= 12:
			break
		pushSeqCmd(0.5, '', '', 'Waiting for the APU RDY light...')
		waited += 0.5
	logStep(f'APU RDY {"on" if ready else "not seen"} after {waited:.1f} s')

	# GEN APU switch ... ON
	pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCEP_GEN_APU', 2) # 0 = TEST, 1 = OFF/RESET, 2 = ON
	# From here to FLIGHT: the order and times of the modified autostart.  XFEED stays closed, as there.
	for pump in ('AFTAUX', 'MAIN2', 'MAIN1', 'FWDAUX'):
		pushSeqCmd(0.2, f'OVERHEAD_CONSOLE.OCFC_ENG1_{pump}', 1) # Fuel pump ... ON
		pushSeqCmd(0, f'OVERHEAD_CONSOLE.OCFC_ENG2_{pump}', 1)
	pushSeqCmd(9, 'OVERHEAD_CONSOLE.OCHC_PTU_1', 1) # PWR XFER 1 ... ON
	pushSeqCmd(0.2, 'OVERHEAD_CONSOLE.OCHC_PTU_2', 1) # PWR XFER 2 ... ON
	pushSeqCmd(0.2, 'OVERHEAD_CONSOLE.OCFC_BU_PWR', 1) # FADEC B/U PWR ... ON

	started = yield from startBothEngines(pushSeqCmd, helper, setCduPower(pushSeqCmd, helper, dt, cold=True))
	if not started:
		stopStart('An engine did not start.')
		return seq

	# The displays while the rotors come up to speed
	yield from showWaypoints(pushSeqCmd, helper, dt)
	if vars['time'] == 'night':
		yield from dimDisplays(pushSeqCmd)
	atSpeed = yield from waitForNumber(pushSeqCmd, helper, 'txt_NR_value', 99, 'NR 100%', 10, 60)
	if atSpeed is False:
		stopStart('Rotor speed is low.')
		return seq
	for number, element in ((1, 'txt_NG_valueLeft'), (2, 'txt_NG_valueRight')): # One engine alone can hold NR 100%.
		running = yield from waitForNumber(pushSeqCmd, helper, element, 53, f'engine {number} NG 53%', 0, 20, floor=10)
		if running is False:
			stopStart(f'Engine {number} is not running.')
			return seq

	# GEN 1, then GEN 2 two seconds later
	pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCEP_GEN_1', 2) # 0 = TEST, 1 = OFF/RESET, 2 = ON
	pushSeqCmd(2, 'OVERHEAD_CONSOLE.OCEP_GEN_2', 2)
	pushSeqCmd(2, 'OVERHEAD_CONSOLE.OCEP_GEN_APU', 1) # GEN APU ... OFF
	pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCHC_PTU_1', 0) # PWR XFER 1 ... OFF
	pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCHC_PTU_2', 0) # PWR XFER 2 ... OFF
	pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCEP_APU', 0) # APU ... OFF
	pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCFC_XFEED', 0) # XFEED ... CLOSE

	# AFCS SYSTEM SEL knob ... BOTH
	pushSeqCmd(quick, 'CANTED_CONSOLE.AFCS_SYSTEM', 2) # 0 = OFF, 1 = 1, 2 = BOTH, 3 = 2, 4 = OFF

	# FIXME: the radar altimeter bug knobs are relative, so the bug is still set by hand.
	pushSeqCmd(dt, 'scriptSpeech', 'Start complete. Set radar altimeter low bug manually.')
	yield from finishStart(pushSeqCmd, dt)

	return seq


###############################################################################
###############################################################################
def HotStart(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3
	quick = 0.1

	pushSeqCmd = helper.makePushSeqCmd(seq)

	pushSeqCmd(0, '', '', "Running Hot Start sequence")

	pushMfdPower(pushSeqCmd, quick, vars)
	pushLights(pushSeqCmd, quick, vars)
	pushCountermeasures(pushSeqCmd, quick)
	yield from setCduPower(pushSeqCmd, helper, dt, cold=False)
	yield from showWaypoints(pushSeqCmd, helper, dt)
	if vars['time'] == 'night':
		yield from dimDisplays(pushSeqCmd)
	yield from finishStart(pushSeqCmd, dt)

	return seq


###############################################################################
###############################################################################
# Fork rebuild (user, 2026-12-25), in the order of the DCS: CH-47F guide's Aircraft Shutdown (pp. 94-95).  Every step the next one depends on is checked.
# What was wrong before (switch positions read in the game afterwards): the ENG COND levers never left FLIGHT, because each has a gate that must be
# pressed first, and the APU never went off, because OFF is a different command.  The power was cut all the same.
# Moving the ENG COND levers to STOP cuts off the engines.  The user allowed that for this Shutdown only (2026-12-25), as an exception to the rule
# that no script does it.  It is done only if the helicopter is known to be on the ground; otherwise the pilot is asked to move the levers.

def readArgument(argument):
	"""A cockpit argument's value, None if DCS doesn't answer.  Call after a yield."""
	for _ in range(2): # DCS now and then misses a query, so ask twice.
		try:
			return float(askDcs(f'Q:0:{argument}').rsplit(':', 1)[-1])
		except ValueError:
			pass
	return None

def heightAboveGround():
	"""Meters above the ground (about 2.3 when parked), None if unknown, e.g. on a server that blocks it."""
	try:
		return float(askDcs('G:LoGetAltitudeAboveGroundLevel').rsplit(':', 1)[-1])
	except ValueError:
		return None

def waitUntilBelow(pushSeqCmd, helper, elements, target, label, fixedTime, limit):
	"""Wait until all these POWER TRAIN numbers are below target.  True = they are, False = not within limit seconds,
	None = not shown, so fixedTime seconds were waited instead.  A generator: use yield from."""
	pushSeqCmd(0, 'scriptText', f'Waiting for {label}...')
	waited = 0
	shown = False
	while True:
		yield
		values = [readNumber(helper, element) for element in elements]
		if waited % 5 == 0:
			logStep(f'{label}: {values}')
		if None not in values:
			shown = True
			if max(values) < target:
				return True
		if not shown and waited >= fixedTime:
			return None
		if waited >= limit:
			return False
		pushSeqCmd(1, '', '', f'Waiting for {label}, now {values}')
		waited += 1

LEVER_GROUND = ('GROUND', 0.5188, 0.6) # name, position, and the reading below which the lever is there
LEVER_STOP = ('STOP', 0, 0.05)
ENGINE_COOLDOWN = 0 # seconds at ground idle before STOP; the guide says 120, DCS's own autostop doesn't wait

def moveLeverBack(pushSeqCmd, dt, number, goal):
	"""ENG COND lever back to LEVER_GROUND or LEVER_STOP: press its gate, then move it.  Never raises a lever that is already there or lower.
	Returns False if the lever is seen not to move.  A generator: use yield from."""
	name, target, limit = goal
	lever = f'OVERHEAD_CONSOLE.OCEC_ENG{number}_arg{ENG_LEVERS[number]}'
	gate = f'OVERHEAD_CONSOLE.OCEC_ENG{number}_arg{ENG_LEVERS[number] + 2}'
	for attempt in range(4):
		yield
		position = readArgument(ENG_LEVERS[number])
		logStep(f'Engine {number} COND lever at {position}')
		if position is not None and position < limit:
			return True
		if position is None and attempt:
			return True # can't be checked
		if attempt == 3:
			return False
		pushSeqCmd(dt, gate, 1, f'Engine {number} COND lever ... gate')
		pushSeqCmd(0, lever, target, f'Engine {number} COND lever ... {name}')
		pushSeqCmd(dt, gate, 0)
		pushSeqCmd(1, '', '', 'Checking the lever')

def cduShutdown(pushSeqCmd, helper, dt):
	"""CDU POWER page, SHUTDOWN pressed twice: EGIs, RWR and CMWS off.  Returns True if the page then says so.  A generator: use yield from."""
	pushPress(pushSeqCmd, dt, 'CDU_RIGHT.CDU-RIGHT-KEY-420', 'Pilot CDU ... INDEX page')
	pushPress(pushSeqCmd, dt, 'CDU_RIGHT.CDU-RIGHT-LSK-L1-424', 'Pilot CDU ... POWER page')
	pushSeqCmd(0.5, '', '', 'Reading the CDU POWER page')
	yield
	if 'pg_title_POWER' not in readPage(helper, PILOT_CDU):
		return False
	for _ in range(2): # The second press, within 3 seconds, confirms.
		pushPress(pushSeqCmd, dt, 'CDU_RIGHT.CDU-RIGHT-LSK-L6-429', 'Pilot CDU ... SHUTDOWN')
	pushSeqCmd(2, '', '', 'Reading the CDU POWER page')
	yield
	page = readPage(helper, PILOT_CDU)
	return 'EGI1_power_OFF' in page and 'EGI2_power_OFF' in page

def apuOff(pushSeqCmd):
	"""APU switch ... OFF.  It has its own command (Button_180, 0.3), as the module's keybind and autostop use; the control map's switch stops at RUN.
	Returns False if the switch is seen not to move.  A generator: use yield from."""
	for _ in range(3):
		yield
		askDcs('C:22:3180:0.3')
		pushSeqCmd(1, '', '', 'APU switch ... OFF')
		yield
		position = readArgument(560) # 0 = OFF, 0.1 = RUN
		if position is None or position < 0.05:
			return True
	return False

def Shutdown(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3
	quick = 0.1

	pushSeqCmd = helper.makePushSeqCmd(seq)

	def stopShutdown(reason):
		logStep(f'Shutdown stopped: {reason}')
		pushSeqCmd(0, 'scriptSpeech', f'{reason} Shutdown stopped.')

	pushSeqCmd(0, '', '', "Running Shutdown sequence")
	yield
	height = heightAboveGround()
	logStep(f'Shutdown: {height} m above the ground')
	if height is not None and height > 5:
		stopShutdown('You are not on the ground.')
		return seq
	pushSeqCmd(dt, 'scriptSpeech', 'Shutdown. Set collective full down and set the parking brake.')

	pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCEP_BATT', 1) # already ON, unless an earlier shutdown went wrong
	pushSeqCmd(quick, 'AN_ALE47.ASE_ARM', 0) # 0 = SAFE, 1 = ARM
	pushSeqCmd(quick, 'CANTED_CONSOLE.AFCS_SYSTEM', 0) # AFCS SYSTEM SEL ... OFF

	# APU, unless it still runs.  Nothing is switched off before it is ready.
	yield
	light = readArgument(563)
	if not apuReady():
		pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCEP_APU', 1, 'APU switch ... RUN') # 0 = OFF, 1 = RUN, 2 = START
		pushSeqCmd(5, 'OVERHEAD_CONSOLE.OCEP_APU', 2, 'APU switch ... START')
		pushSeqCmd(2, 'OVERHEAD_CONSOLE.OCEP_APU', 1, 'APU switch ... back to RUN')
		if light is None:
			pushSeqCmd(15, '', '', "Can't read the APU RDY light, waiting 15 seconds")
		else:
			waited = 0
			while True:
				yield
				if apuReady():
					break
				if waited >= 40:
					stopShutdown('The APU did not start.')
					return seq
				pushSeqCmd(1, '', '', 'Waiting for the APU RDY light...')
				waited += 1
	logStep('APU ready')

	pushSeqCmd(dt, 'OVERHEAD_CONSOLE.OCEP_GEN_APU', 2, 'GEN APU ... ON') # 0 = TEST, 1 = OFF/RESET, 2 = ON
	pushSeqCmd(3, 'OVERHEAD_CONSOLE.OCEP_GEN_1', 1, 'GEN 1 ... OFF')
	pushSeqCmd(2, 'OVERHEAD_CONSOLE.OCEP_GEN_2', 1, 'GEN 2 ... OFF')
	pushSeqCmd(dt, 'OVERHEAD_CONSOLE.OCHC_PTU_1', 1, 'PWR XFER 1 ... ON') # hydraulics while the rotors slow down
	pushSeqCmd(dt, 'OVERHEAD_CONSOLE.OCHC_PTU_2', 1, 'PWR XFER 2 ... ON')

	for number in ENG_LEVERS:
		moved = yield from moveLeverBack(pushSeqCmd, dt, number, LEVER_GROUND)
		if not moved:
			stopShutdown(f'Engine {number} lever did not move to ground.')
			return seq
	pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCFC_XFEED', 0) # XFEED ... CLOSE

	# Levers to STOP.  The fuel pumps stay on until the engines have stopped.
	pushSeqCmd(ENGINE_COOLDOWN, '', '', 'Engines at ground idle')
	yield
	height = heightAboveGround()
	stopSet = height is not None and height <= 5
	logStep(f'Before STOP: {height} m above the ground')
	if stopSet:
		for number in ENG_LEVERS:
			moved = yield from moveLeverBack(pushSeqCmd, dt, number, LEVER_STOP)
			stopSet = stopSet and moved
	if not stopSet:
		pushSeqCmd(0, 'scriptSpeech', 'Engines at ground idle. Move both engine condition levers to stop.')
		pushSeqCmd(0, 'scriptText', "The script couldn't do this: press each ENG COND lever gate and move both levers to STOP.")
	waited = 0
	while True:
		yield
		positions = [readArgument(argument) for argument in ENG_LEVERS.values()]
		if None not in positions and max(positions) < 0.05:
			break
		if waited >= 600:
			stopShutdown('The engine levers are not at stop.')
			return seq
		pushSeqCmd(1, '', '', 'Waiting for both ENG COND levers to be at STOP')
		waited += 1
	logStep(f'Levers at STOP after {waited} s')
	stopped = yield from waitUntilBelow(pushSeqCmd, helper, ('txt_NG_valueLeft', 'txt_NG_valueRight'), 10, 'both engines to stop', 30, 90)
	if stopped is False:
		stopShutdown('An engine is still running.')
		return seq

	for pump in ('ENG1_MAIN1', 'ENG1_MAIN2', 'ENG1_FWDAUX', 'ENG1_AFTAUX', 'ENG2_MAIN1', 'ENG2_MAIN2', 'ENG2_FWDAUX', 'ENG2_AFTAUX'):
		pushSeqCmd(quick, f'OVERHEAD_CONSOLE.OCFC_{pump}', 0) # Fuel pump ... OFF
	pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCFC_BU_PWR', 0) # FADEC B/U PWR ... OFF

	avionicsOff = yield from cduShutdown(pushSeqCmd, helper, dt)
	logStep(f'CDU SHUTDOWN confirmed: {avionicsOff}')
	if not avionicsOff:
		pushSeqCmd(0, 'scriptText', "Couldn't confirm the CDU SHUTDOWN.  Check the CDU POWER page.")
	pushSeqCmd(15, '', '', 'EGIs need 15 seconds before the APU generator goes off')

	# No wait for the rotors to stop (user, 2026-12-25).  The guide has PWR XFER go off only after that.
	pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCHC_PTU_1', 0) # PWR XFER 1 ... OFF
	pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCHC_PTU_2', 0) # PWR XFER 2 ... OFF
	for knob in ('PILOT_INBOARD.MFD-PL-PWR-902', 'PILOT_OUTBOARD.MFD-PR-PWR-938', 'COPILOT_INBOARD.MFD-CR-PWR-830', 'COPILOT_OUTBOARD.MFD-CL-PWR-794', 'CENTER.MFD-CTR-PWR-866'):
		pushSeqCmd(quick, f'MFD_{knob}', 0) # MFD ... OFF

	# Lights.  EMER EXIT must be disarmed before the battery goes off, or the emergency lights come on.
	pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCLP_EMER', 0) # 0 = DISARM, 1 = TEST, 2 = ARM
	pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCLP_ANTICOL_MODE', 0) # 0 = OFF
	pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCLP_FORM', 1) # 0 = NVG, 1 = OFF, 2 = NORM
	pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCLP_POSN', 1) # 0 = DIM, 1 = OFF, 2 = BRT
	pushSeqCmd(quick, 'OVERHEAD_CONSOLE.OCLP_DOME', 1) # 0 = WHT, 1 = OFF, 2 = NVG
	for knob in ('CONSOLE', 'STICK', 'CTR', 'PLT', 'CPLT', 'OVHD'):
		pushSeqCmd(quick, f'OVERHEAD_CONSOLE.OCLP_{knob}_DIMMER', 0)

	pushSeqCmd(dt, 'OVERHEAD_CONSOLE.OCEP_GEN_APU', 1, 'GEN APU ... OFF')
	pushSeqCmd(2, '', '', 'Then the APU')
	apuIsOff = yield from apuOff(pushSeqCmd)
	if not apuIsOff:
		stopShutdown('The APU switch did not go off.') # The battery stays on, so the APU can still be controlled.
		return seq
	pushSeqCmd(5, 'OVERHEAD_CONSOLE.OCEP_BATT', 0, 'BATT ... OFF')
	pushSeqCmd(dt, 'scriptSpeech', 'Shutdown complete.')
	yield
	logStep('Shutdown finished')

	return seq
