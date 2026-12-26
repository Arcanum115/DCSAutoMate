# Return a Dictionary of script data.  The 'scripts' key is a list of scripts that users will be selecting from.  Each script has an associated 'function', which is the name of the function in this file that will be called to generate the command sequence, and a dictionary of 'vars' that the user will be prompted to choose from before running the script, and will be passed into the sequence generating function.
import math


def getScriptData():
	return {
		'moduleName': 'F-15ESE',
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
					'alignment': {
						'label': 'Alignment',
						'options': {
							'storedHeading': 'Stored Heading',
							'full': 'Full',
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
				'name': 'Air Start',
				'function': 'AirStart',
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
			{
				'name': 'Load Route',
				'function': 'LoadRoute',
				'vars': {
					'routeFile': {
						'label': 'Route File',
						'type': 'dropdown',
						'function': 'getRouteFiles',
					},
					'routeName': {
						'label': 'Route Name',
						'type': 'dropdown',
						'function': 'getRouteNames',
						'params': ['routeFile'],
					},
					'altitude': {
						'label': 'Altitude',
						'options': {
							'forceGround': 'Force Ground',
							'useWaypointAltitudes': 'Use Waypoint Altitudes',
						},
					},
					'startingWaypoint': {
						'label': 'Starting Waypoint',
						'type': 'text',
						'default': '1',
					},
					'setAsTargetPoints': {
						'label': 'Set As Target Points',
						'options': {
							'yes': 'Yes',
							'no': 'No',
						},
					},
				},
			},
			{
				'name': 'Load Scratchpad',
				'function': 'LoadScratchpad',
				'vars': {
					'scratchpadFile': {
						'label': 'Scratchpad File',
						'type': 'dropdown',
						'function': 'getScratchpadFiles',
					},
					'startingWaypoint': {
						'label': 'Starting Waypoint',
						'type': 'text',
						'default': '1',
					},
					'setAsTargetPoints': {
						'label': 'Set As Target Points',
						'options': {
							'yes': 'Yes',
							'no': 'No',
						},
					},
				},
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
			#		'startingWaypoint': {
			#			'label': 'Starting Waypoint',
			#			'type': 'text',
			#			'default': '1',
			#		},
			#	},
			#},
		],
	}

# Fork addition (user, 2026-12-17): the Modern F-15E (datalink) mod adds an AVNCS / RECCE panel on the right console.  It is installed when its cockpit files are in Saved Games.
def modernF15ePanel():
	try:
		import glob, os
		return len(glob.glob(os.path.join(os.path.expanduser('~'), 'Saved Games', 'DCS*', 'WDL_Cockpit', 'AVNCS', 'clickabledata.lua'))) > 0
	except Exception:
		return False

# With the mod: HMD knob ... maximum brightness, RECCE switch ... ON (or both off for the shutdown).  Without the mod nothing is sent.
def pushModernF15ePanel(pushSeqCmd, dt, on=True):
	if modernF15ePanel():
		# The knob only follows the mod's own key commands (HOTAS device, 3973 down / 3974 up, one 5% step each); the panel command 3001 sent directly did nothing (seen 2026-12-18).
		# 25 steps did not always reach the stop, so 32 are sent (25% more), 0.033 s apart instead of 0.05 (50% faster) (user, 2026-12-22).
		for _ in range(32):
			pushSeqCmd(0.033, 'MODERN_F15E.HMD_BRT_INC' if on else 'MODERN_F15E.HMD_BRT_DEC', 1.0)
		pushSeqCmd(dt, 'MODERN_F15E.RECCE', 1.0 if on else 0.0) # 0 = OFF, 1 = ON

# Fork addition (user, 2026-12-18): ARMT > A/A page, push button 2 pressed until its label reads SHOW.  Done on the front right MPD, which must be on its MENU 1 page, and left there.
# The label is read from DCS before each press (custom.MPD_FRIGHT_ELEMENT_IDS, config/customControls/F-15ESE.json), so it ends on SHOW whatever it started on.
# If the label can't be read nothing is pressed blind.  A generator: use yield from.
def mpdButtonLabel(helper, button):
	"""The text beside a front right MPD push button (e.g. 'PB02'), upper case with no spaces or line breaks; None if the page shows no label there or couldn't be read."""
	dump = helper.read('custom.MPD_FRIGHT_ELEMENT_IDS', default='')
	try:
		# What DCS gave for the last read, kept so a wrong result can be looked into afterwards.
		import os, time
		with open(os.path.join(os.path.expanduser('~'), 'Saved Games', 'DCS', 'Logs', 'DCSAutoMate-F-15E-mpd-read.txt'), 'a', encoding='utf-8') as log:
			log.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} {button} {dump!r}\n')
	except Exception:
		pass
	for chunk in (dump if isinstance(dump, str) else '').split(';'):
		ordinal, separator, rest = chunk.partition('=')
		name, bar, value = rest.partition('|')
		if separator and bar and button in name.upper(): # the A/A page calls it PACS_PB02_LABEL
			return ''.join(value.upper().split())
	return None

# PB2 on the A/A page steps SAUT UNK > SMED > SSML > SLRG > SHOH and round again (seen 2026-12-18); a fresh jet has SAUT UNK.
# PB2 is the AIM-120 target size (manual 10.4).  SHOH is the user's choice (2026-12-18): better results against targets jamming the radar and missiles.  Keep it.
# Cold Start and Hot Start no longer run this step (user, 2026-12-25); only SetAirToAirShow does.
AA_PB2_ORDER = ('SAUT', 'SMED', 'SSML', 'SLRG', 'SHO')

def aim120Count(helper):
	"""How many AIM-120s DCS says are on the aircraft; None if the loadout couldn't be read.  Call in a live script, after a yield.

	LoGetPayloadInfo gives each station's weapon type as four numbers: 4, 4, 7 is an air to air missile, and the last is 24 for the AIM-120B and 106 for the AIM-120C (the B seen on the jet 2026-12-18).
	Mod missiles with other numbers are caught by '120' in the station's CLSID.
	"""
	payload = helper.read('telemetry/LoGetPayloadInfo', default=None)
	if not isinstance(payload, dict):
		payload = helper.read('telemetry/LoGetPayloadInfo', default=None) # DCS now and then misses a telemetry query, so ask twice.
	stations = payload.get('Stations') if isinstance(payload, dict) else None
	if not isinstance(stations, (list, dict)):
		return None
	total = 0
	for station in (stations.values() if isinstance(stations, dict) else stations):
		if not isinstance(station, dict):
			continue
		weapon = station.get('weapon') if isinstance(station.get('weapon'), dict) else {}
		missile = (weapon.get('level1'), weapon.get('level2'), weapon.get('level3')) == (4, 4, 7)
		if missile and (weapon.get('level4') in (24, 106) or '120' in str(station.get('CLSID', ''))):
			try:
				total += int(station.get('count') or 0)
			except (TypeError, ValueError):
				pass
	return total

def pushAirToAirShow(pushSeqCmd, helper, dt):
	def press(msg=''):
		pushSeqCmd(dt, 'MPD_FRIGHT.Button_02', 1, msg)
		pushSeqCmd(dt, 'MPD_FRIGHT.Button_02', 0)

	def stepsToShow(label):
		for index, start in enumerate(AA_PB2_ORDER):
			if label and label.startswith(start):
				return len(AA_PB2_ORDER) - 1 - index
		return None

	# AIM-120s aboard?  Without them the A/A page has no PB2 option, so the page isn't opened at all (user, 2026-12-18).
	pushSeqCmd(0, '', '', 'Checking the loadout for AIM-120s')
	yield # Run everything queued so far, then ask DCS what is loaded.
	loaded = aim120Count(helper)
	if loaded == 0:
		pushSeqCmd(0, '', '', 'No AIM-120s loaded, A/A SHOW skipped')
		return
	pushSeqCmd(0, '', '', 'Loadout could not be read, checking the A/A page instead' if loaded is None else f'{loaded} AIM-120 loaded')

	press('Right MPD ... ARMT')
	press('Right MPD ... A/A')
	pushSeqCmd(max(dt, 1.0), '', '', 'Reading A/A push button 2') # Give the page time to draw.
	yield # Run everything queued so far, then read the label.
	first = mpdButtonLabel(helper, 'PB02')
	steps = stepsToShow(first)
	if steps is None:
		# No option beside PB2: the page only offers it with AIM-120s loaded (user, 2026-12-18).  Nothing is pressed blind.
		pushSeqCmd(0, '', '', f'A/A push button 2 has no SHOW option (label read: {first}), left alone')
		steps = 0
		first = first or 'nothing'
	for _ in range(steps):
		press(f'A/A push button 2 read {first}, pressing for SHOW')
	if steps:
		pushSeqCmd(max(dt, 1.0), '', '', 'Checking A/A push button 2')
		yield
		after = mpdButtonLabel(helper, 'PB02')
		pushSeqCmd(0, '', '', f'A/A push button 2 now reads {after}')
		if after is not None and 'SHO' not in after and after != first:
			pushSeqCmd(dt, 'scriptSpeech', "Air to air push button 2 did not reach show.  Set it by hand.")
	else:
		pushSeqCmd(0, '', '', f'A/A push button 2 reads {first}, no presses needed')
	# Back to MENU 1.  MENU on the A/A page only goes back to the ARMT page (seen 2026-12-18), so press PB11 until the menu's PROG label is there.
	for pressed in range(1, 4):
		pushSeqCmd(dt, 'MPD_FRIGHT.Button_11', 1)
		pushSeqCmd(dt, 'MPD_FRIGHT.Button_11', 0)
		pushSeqCmd(max(dt, 0.5), '', '', 'Reading the right MPD')
		yield
		if mpdButtonLabel(helper, 'PB06') == 'PROG' and mpdButtonLabel(helper, 'PB01') == 'ADI':
			break
		if pressed == 2 and mpdButtonLabel(helper, 'PB11') is None:
			break # the display can't be read at all: two presses is the way back from the A/A page


# Fork addition: the A/A SHOW step on its own, from whatever page the right MPD is on.
def SetAirToAirShow(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3

	pushSeqCmd = helper.makePushSeqCmd(seq)

	# Power switch ON returns the right MPD to MENU 1 from anywhere.
	pushSeqCmd(dt, 'MPD_FRIGHT.Switch_Power', 0) # 0 = ON, 1 = middle, 2 = OFF
	pushSeqCmd(dt, 'MPD_FRIGHT.Switch_Power', 1)
	yield from pushAirToAirShow(pushSeqCmd, helper, dt)

	return seq


def getInfo():
	return ''

def Test(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3

	pushSeqCmd = helper.makePushSeqCmd(seq)

	# Test code here...

	return seq


###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
def ColdStart(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3

	pushSeqCmd = helper.makePushSeqCmd(seq)

	insAlignTimeSH = 1 * 60 + 10 # 1m5s, extra 10 seconds as buffer in case of MP lag.
	insAlignTimeGC = 4 * 60 + 10 # 4m5s, extra 10 seconds as buffer in case of MP lag.

	pushSeqCmd(0, '', '', "Running Cold Start sequence")
	pushSeqCmd(dt, 'scriptSpeech', 'Set throttle to minimum.')

	# Set lights
	if vars.get('time') == 'day':
		# Internal lights:
		# Front console lights
		pushSeqCmd(dt, 'INTLT.console_lt_knob', 1.0)
		# Rear console lights
		pushSeqCmd(dt, 'INTLT.rc_console_lt_knob', 1.0)
		# Front instrument panel lights
		pushSeqCmd(dt, 'INTLT.inst_pnl_lt_knob', 1.0)
		# Rear instrument panel lights
		pushSeqCmd(dt, 'INTLT.rc_inst_pnl_lt_knob', 1.0)
		# Front day/night mode
		pushSeqCmd(dt, 'INTLT.daynite_mode_sw', 1) # 0 = NIGHT, 1 = DAY
		# Rear day/night mode
		pushSeqCmd(dt, 'INTLT.rc_daynite_mode_sw', 1) # 0 = NIGHT, 1 = DAY
		# HUD ... ON and brightness as desired (knob on UFC)
		pushSeqCmd(dt, 'HUDCTRL.HUD_BRT_Knob', 1.0)
		# HUD day/night mode
		pushSeqCmd(dt, 'HUDCTRL.HUD_MODE_Switch', 0) # 0 = DAY, 1 = AUTO, 2 = NIGHT??
		# Front UFC brightness ... As desired (knob on UFC)
		pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_BRT_CTRL', 1.0)
		# Front Gauges/UFC backlights
		pushSeqCmd(dt, 'INTLT.ufc_bcklt_br_knob', 1.0)
		# Rear UFC brightness ... As desired (knob on UFC)
		pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_BRT_CTRL', 1.0)
		# Rear Gauges/UFC backlights
		pushSeqCmd(dt, 'INTLT.rc_ufc_bcklt_br_knob', 1.0)

		# External lights:
		# Anti-collision light
		pushSeqCmd(dt, 'EXTLT.anticoll_lt_sw', 0)
		# Formation lights ... BRT (fork change)
		pushSeqCmd(dt, 'EXTLT.formation_lt_knob', 6) # 0 = OFF ... 6 = BRT
		# Position lights
		pushSeqCmd(dt, 'EXTLT.pos_lt_knob', 0)
		# Tail flood lights
		pushSeqCmd(dt, 'EXTLT.vert_tail_lt_sw', 0)
	else:
		# Internal lights:
		# Front console lights
		pushSeqCmd(dt, 'INTLT.console_lt_knob', 0.5)
		# Rear console lights
		pushSeqCmd(dt, 'INTLT.rc_console_lt_knob', 0.5)
		# Front instrument panel lights
		pushSeqCmd(dt, 'INTLT.inst_pnl_lt_knob', 0.5)
		# Rear instrument panel lights
		pushSeqCmd(dt, 'INTLT.rc_inst_pnl_lt_knob', 0.5)
		# Front day/night mode
		pushSeqCmd(dt, 'INTLT.daynite_mode_sw', 0) # 0 = NIGHT, 1 = DAY
		# Rear day/night mode
		pushSeqCmd(dt, 'INTLT.rc_daynite_mode_sw', 0) # 0 = NIGHT, 1 = DAY
		# HUD ... ON and brightness as desired (knob on UFC)
		pushSeqCmd(dt, 'HUDCTRL.HUD_BRT_Knob', 0.5)
		# HUD day/night mode
		pushSeqCmd(dt, 'HUDCTRL.HUD_MODE_Switch', 2) # 0 = DAY, 1 = AUTO, 2 = NIGHT??
		# Front UFC brightness ... As desired (knob on UFC)
		pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_BRT_CTRL', 0.5)
		# Front Gauges/UFC backlights
		pushSeqCmd(dt, 'INTLT.ufc_bcklt_br_knob', 0.5)
		# Rear UFC brightness ... As desired (knob on UFC)
		pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_BRT_CTRL', 0.5)
		# Rear Gauges/UFC backlights
		pushSeqCmd(dt, 'INTLT.rc_ufc_bcklt_br_knob', 0.5)

		# External lights:
		# Anti-collision light
		pushSeqCmd(dt, 'EXTLT.anticoll_lt_sw', 0)
		# Formation lights ... BRT (fork change)
		pushSeqCmd(dt, 'EXTLT.formation_lt_knob', 6) # 0 = OFF ... 6 = BRT
		# Position lights
		pushSeqCmd(dt, 'EXTLT.pos_lt_knob', 0)
		# Tail flood lights
		pushSeqCmd(dt, 'EXTLT.vert_tail_lt_sw', 0)

	# L and R GEN switches ... ON
	pushSeqCmd(dt, 'EPSS.generator_left_sw', 1)
	pushSeqCmd(dt, 'EPSS.generator_right_sw', 1)
	# L and R ENG CONTR switches ... ON (right console forward middle)
	pushSeqCmd(dt, 'DEEC.left_eng_ctrl_sw', 1)
	pushSeqCmd(dt, 'DEEC.right_eng_ctrl_sw', 1)
	#L and R ENG MASTER switches ... ON (right console forward, black guarded switches)
	pushSeqCmd(dt, 'DEEC.left_eng_master_cover', 1)
	pushSeqCmd(dt, 'DEEC.left_eng_master_sw', 1)
	pushSeqCmd(dt, 'DEEC.left_eng_master_cover', 0)
	pushSeqCmd(dt, 'DEEC.right_eng_master_cover', 1)
	pushSeqCmd(dt, 'DEEC.right_eng_master_sw', 1)
	pushSeqCmd(dt, 'DEEC.right_eng_master_cover', 0)
	# STARTER switch ... ON (right console forward)
	pushSeqCmd(dt, 'EPSS.starter_gen_sw', 1)
	# AIR COND switch ... AUTO (right console forward outboard)
	pushSeqCmd(dt, 'ECS.airco_auto_man_off_sw', 2)
	# Air conditioner ... MIN
	pushSeqCmd(dt, 'ECS.airco_max_norm_min_sw', 0) # 0 = MIN, 1 = NORM, 2 = MAX
	# CONF TANK switch ... TRANS (left console forward)
	#pushSeqCmd(dt, 'AFSS.fueltrnfr_cft_sw', 2) # Should be on NORM I think??
	# L and R INLET switches ... AUTO (left console forward outboard)
	pushSeqCmd(dt, 'DEEC.left_inlet_sw', 0) # 0 = AUTO, 1 = EMERG
	pushSeqCmd(dt, 'DEEC.right_inlet_sw', 0) # 0 = AUTO, 1 = EMERG
	# JET FUEL STARTER handle ... Pull (left click) (right lower instrument panel)
	pushSeqCmd(dt, 'EPSS.cmd_3386', 1)
	#pushSeqCmd(1, 'EPSS.cmd_3386', 0)
	# Wait for Ready light to turn on.
	pushSeqCmd(5, '', '', 'Starter Ready light is on')

	# Start right engine
	# Right fingerlift
	pushSeqCmd(dt, 'DEEC.right_eng_finger_lift', 1)
	pushSeqCmd(dt, 'DEEC.right_eng_finger_lift', 0)
	pushSeqCmd(dt, '', '', 'Wait for 26% RPM')
	pushSeqCmd(23, '', '', 'Right engine at 26% RPM')
	# Right throttle to IDLE
	pushSeqCmd(dt, 'scriptSimCommand', 'iCommandRightEngineStart') # Right throttle IDLE
	pushSeqCmd(50, '', '', 'Right engine at 72% RPM')

	# Start left engine
	# left fingerlift
	pushSeqCmd(dt, 'DEEC.left_eng_finger_lift', 1)
	pushSeqCmd(dt, 'DEEC.left_eng_finger_lift', 0)
	pushSeqCmd(dt, '', '', 'Wait for 26% RPM')
	pushSeqCmd(23, '', '', 'Left engine at 26% RPM')
	# Left throttle to IDLE
	pushSeqCmd(dt, 'scriptSimCommand', 'iCommandLeftEngineStart') # Left throttle IDLE
	pushSeqCmd(50, '', '', 'Left engine at 72% RPM')

	# BRAKEHOLD switch ... ON
	pushSeqCmd(dt, 'LGS.park_brake_sw', 1)

	# MIC switch ... ON
	pushSeqCmd(dt, 'ICS.cmd_3509', 1)

	# Radios
	# Radio 1 ... ON
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PRESET_SW_LEFT', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PRESET_SW_LEFT', 0)
	# Radio 2 ... ON
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PRESET_SW_RIGHT', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PRESET_SW_RIGHT', 0)
	# Radio 1 Manual mode
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_GREC_CM_LEFT', 1) # Press
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_GREC_CM_LEFT', 0) # Release
	# Radio 2 Manual mode
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_GREC_CM_RIGHT', 1) # Press
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_GREC_CM_RIGHT', 0) # Release
	# Radio volumes
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_VOL_R1', 1.0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_VOL_R2', 1.0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_VOL_R3', 1.0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_VOL_R4', 1.0)

	# OXYGEN supply switch ... ON (right console forward)
	pushSeqCmd(dt, 'ECS.oxy_pbg_on_off_sw', 1)

	# Canopy ... Close and seal (lever on right canopy rail)
	pushSeqCmd(dt, 'CNPYSYST.cnpy_lever', 2)
	pushSeqCmd(6, 'CNPYSYST.cnpy_lever', 3)

	# MFDs ... ON (click the rocker switch on each MFD)
	# 0 = ON, 1 = middle, 2 = OFF
	pushSeqCmd(dt, 'MPD_FLEFT.Switch_Power', 0)
	pushSeqCmd(dt, 'MPD_FLEFT.Switch_Power', 1)
	pushSeqCmd(dt, 'MPD_FRIGHT.Switch_Power', 0)
	pushSeqCmd(dt, 'MPD_FRIGHT.Switch_Power', 1)
	pushSeqCmd(dt, 'MPCD_FCENTER.Switch_Power', 0)
	pushSeqCmd(dt, 'MPCD_FCENTER.Switch_Power', 1)

	# Begin alignment
	pushSeqCmd(dt, 'scriptSpeech', "Beginning INS alignment.")
	# INS knob ... STORE for stored heading (1 min), or GC ALIGN (gyrocompass) for full alignment (4 mins)
	if vars.get('alignment') == 'storedHeading':
		pushSeqCmd(dt, 'scriptTimerStart', name='alignTimer', duration=insAlignTimeSH)
		pushSeqCmd(dt, 'INS.ins_knob', 1) # 0 = OFF, 1 = STORE, 2 = GC, 3 = NAV
	else:
		pushSeqCmd(dt, 'scriptTimerStart', name='alignTimer', duration=insAlignTimeGC)
		pushSeqCmd(dt, 'INS.ins_knob', 2) # 0 = OFF, 1 = STORE, 2 = GC, 3 = NAV

	# IFF mode ... 4A
	pushSeqCmd(dt, 'IFF_TRN.mode_sw', 1)

	# IFF reply switch ... LIGHT
	pushSeqCmd(dt, 'IFF_TRN.rec_sw', 2)

	# TF RDR switch ... STBY (left console middle, behind throttle)
	pushSeqCmd(dt, 'TFR.tf_rdr_sw', 1) # 0 = OFF, 1 = STBY, 2 = ON

	# Auto Fly Up switch
	pushSeqCmd(dt, 'TFR.flyup_cover', 1) # Cover open
	pushSeqCmd(dt, 'TFR.flyup_sw', 1) # 0 = ARMED (down), 1 = DISARMED (up)
	pushSeqCmd(dt, 'TFR.flyup_cover', 0) # Cover close

	# RDR ALT switch ... ON (left console middle, behind throttle)
	pushSeqCmd(dt, 'CARA.rdr_alt_sw', 1) # 0 = OFF, 1 = ON, 2 = OVERIDE

	# RADAR switch ... ON (radar will stay off while weight-on-wheels) (left console middle, behind throttle)
	pushSeqCmd(dt, 'AN_APG70.rdr_power_sw', 2) # 0 = OFF, 1 = STBY, 2 = ON, 3 = EMERG

	# NCTR switch ... ON
	pushSeqCmd(dt, 'AN_APG70.nctr_sw', 1)

	# NAV FLIR switch ... ON (turns on NAV FLIR for use in both MFD and HUD) (left console middle, behind throttle)
	pushSeqCmd(dt, 'NAVPOD.nav_flir_sw', 2) # 0 = OFF, 1 = STBY, 2 = ON
	# NAV FLIR GAIN/BRIGHTNESS knob ... As desired (left console middle)
	# TODO, not sure if needed

	# JTIDS knob ... NORM (left console middle, behind throttle)
	pushSeqCmd(dt, 'RDRCTRL_AA.jtids_knob', 2) # 0 = OFF, 1 = POLL, 2 = NORM, 3 = SIL, 4 = HOLD

	# CAS YAW, ROLL, and PITCH switches ... ON (left console forward inboard)
	pushSeqCmd(dt, 'FLCTRL.cmd_3452', 1)
	pushSeqCmd(dt, 'FLCTRL.cmd_3453', 1)
	pushSeqCmd(dt, 'FLCTRL.pitch_sw', 1)

	# SAI (Standby Attitude Indicator) ... Uncage and center (left lower instrument panel)
	pushSeqCmd(dt, 'FLINST.art_hor_uncage', 1)
	pushSeqCmd(dt, 'FLINST.art_hor_adj', 0.5)
	pushSeqCmd(dt, 'FLINST.art_hor_uncage', 0)

	# Backup altimeter ... Set to match QNH (current altitude above sea level)
	# TODO

	# Fuel totalizer ... EXT WNG
	pushSeqCmd(dt, 'FLINST.fuelqty_totalizer', 3) # 0 = FEED, 1 = INTL WNG, 2 = TANK 1, 3 = EXT WNG, 4 = EXT CTR, 5 = CONF TANK, not sure if BIT is selectable??

	# BINGO fuel knob is left where the pilot has it (fork change, user 2026-12-22).

	# Add UFC DATA to HUD
	# Return to MENU 1 screen from anywhere with DATA, MENU.  Go to DATA 1 screen from anywhere with MENU, DATA.
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_DATA', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_DATA', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_9', 1) # Radar alt in HUD
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_9', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_3', 1) # TAS in HUD
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_3', 0)
	# Return to MENU 1.
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 0)
	# Disable LAW
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_1', 1) # LAW
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_1', 0)

	# Set Radio 2 MAN-AM mode ON
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_6', 1) # Radio 2
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_6', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_9', 1) # MAN-AM
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_9', 0)
	# Return to MENU 1.
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 0)

	# Set up IFF
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_3', 1) # IFF
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_3', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_9', 1) # MC (Mode C/Charlie, adds pressure altitude to your Mode 3 transmissions)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_9', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_7', 1) # AAI SLV
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_7', 0)
	# Return to MENU 1.
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 0)

	# Set up AAI/EID interrogation
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_8', 1) # AAI/EID page
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_8', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_7', 1) # AUTO ID (first press sets to STT)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_7', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_7', 1) # AUTO ID (second press sets to PDT (which includes STT))
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_7', 0)
	# Return to MENU 1.
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 0)

	# PROGRAM MFDS
	def pressMfdButtons(frontRear, mfd, buttons):
		frontPrefixes = {
			'left': 'MPD_FLEFT',
			'right': 'MPD_FRIGHT',
			'center': 'MPCD_FCENTER',
		}
		rearPrefixes = {
			'leftColor': 'MPCD_RLEFT',
			'left': 'MPD_RLEFT',
			'right': 'MPD_RRIGHT',
			'rightColor': 'MPCD_RRIGHT',
		}

		for button in buttons:
			if frontRear == 'front':
				device = frontPrefixes[mfd]
			elif frontRear == 'rear':
				device = rearPrefixes[mfd]

			# If it's the POWER button, 0 is on and 1 is back to middle position.
			if button == 'PW':
				# 0 = ON, 1 = middle, 2 = OFF
				pushSeqCmd(dt, device + '.Switch_Power', 0) # ON
				pushSeqCmd(dt, device + '.Switch_Power', 1) # middle
			# Else it's a regular button where 1 is press and 0 is release.
			else:
				btnNum = int(button[1:])
				btnName = device + f'.Button_{btnNum:02d}'
				pushSeqCmd(dt, btnName, 1) # Press
				pushSeqCmd(dt, btnName, 0) # Release

	# Left MFD
	pressMfdButtons('front', 'left', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		# Start programming.
		'B6', # PROG
		'B15', # A/A RDR
		'B14', # A/G RDR
		'B12', # TPOD
		# End programming.
		'B6', #PROG
	])

	# Right MFD
	pressMfdButtons('front', 'right', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		# Start programming.
		'B6', # PROG
		'B12', # TPOD
		'B3', # HSI
		'B4', # TF
		# End programming.
		'B6', # PROG
	])

	# Center MFD
	pressMfdButtons('front', 'center', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		# Start programming.
		'B6', # PROG
		'B5', # TSD
		'B3', # HSI
		'B2', # ARMT
		# End programming.
		'B6', # PROG
		# END PROGRAM MFDS
	])

	# Set up TF radar on Right MFD
	pressMfdButtons('front', 'right', [
		# Start programming.
		'B4', # TF
		'B10', # VLC
		'B1', # 100
		'B5', # SOFT toggle to HARD
		'B11', # M, return to menu
	])

	# Set takeoff trim.
	pushSeqCmd(dt, 'FLCTRL.cmd_3457', 1) # Press
	pushSeqCmd(5, 'FLCTRL.cmd_3457', 0) # Release after 5 seconds

	# Ejection seat ... ARM (lever on left forward base of seat)
	pushSeqCmd(dt, 'CNPYSYST.seat_arm_handle', 1)

	# Master Arm ... ON
	pushSeqCmd(dt, 'PACS.Master_Arm_SW', 1)

	# SET UP BACK SEAT
	# All MFDs ... ON
	# 0 = ON, 1 = middle, 2 = OFF
	pushSeqCmd(dt, 'MPCD_RLEFT.Switch_Power', 0)
	pushSeqCmd(dt, 'MPCD_RLEFT.Switch_Power', 1)
	pushSeqCmd(dt, 'MPD_RLEFT.Switch_Power', 0)
	pushSeqCmd(dt, 'MPD_RLEFT.Switch_Power', 1)
	pushSeqCmd(dt, 'MPD_RRIGHT.Switch_Power', 0)
	pushSeqCmd(dt, 'MPD_RRIGHT.Switch_Power', 1)
	pushSeqCmd(dt, 'MPCD_RRIGHT.Switch_Power', 0)
	pushSeqCmd(dt, 'MPCD_RRIGHT.Switch_Power', 1)
	# SAI (Standby Attitude Indicator) ... Uncage and center (instrument panel center)
	pushSeqCmd(dt, 'FLINST.cmd_3401', 1)
	pushSeqCmd(dt, 'FLINST.rc_art_hor_adj', 0.5)
	pushSeqCmd(dt, 'FLINST.cmd_3401', 0)
	# Backup altimeter ... Set to match QNH (current altitude above sea level)
	# TODO

	# Radio volumes
	pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_VOL_R1', 1.0)
	pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_VOL_R2', 1.0)
	pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_VOL_R3', 1.0)
	pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_VOL_R4', 1.0)

	# TGT FLIR switch ... ON (left console middle, behind left hand controller)
	pushSeqCmd(dt, 'TGPCTRL.tpod_pwr_sw', 2) # 0 = OFF, 1 = STBY, 2 = ON
	# LASER switch ... ARM (left console middle, behind left hand controller)
	pushSeqCmd(dt, 'TGPCTRL.tpod_laser_sw', 1) # 0 = SAFE, 1 = ARM
	# RWR/ICS mode switch ... COMBAT
	pushSeqCmd(dt, 'TEWS.rwr_ics_mode_sw', 1) # 0 = TRNG, 1 = COMBAT
	# ICS operational mode switch ... AUTO
	pushSeqCmd(dt, 'EWS_JMR.ics_mode_sw', 1) # 0 = STBY, 1 = AUTO, 2 = MAN
	# MIC switch ... ON
	pushSeqCmd(dt, 'ICS.cmd_3427', 1)

	# OXYGEN supply switch ... ON (right console forward, in front of right hand controller)
	pushSeqCmd(dt, 'ECS.cmd_3573', 1)
	# ICS power switch ... ON
	pushSeqCmd(dt, 'EWS_JMR.ics_power_sw', 1)
	# RWR switch ... ON (right console middle, behind right hand controller)
	pushSeqCmd(dt, 'TEWS.rwr_power_sw', 1)
	# EWWS switch ... ON (right console middle, behind right hand controller)
	pushSeqCmd(dt, 'TEWS.ewss_power_sw', 1)
	# CMD MODE knob ... AUTO (right console middle)
	pushSeqCmd(dt, 'EWS_CMD.cmd_mode_knob', 4) # AUTO (fork change; upstream used SEMIAUTO).  0 = OFF, 1 = STBY, 2 = MAN ONLY, 3 = SEMIAUTO, 4 = AUTO

	# Left MFCD
	pressMfdButtons('rear', 'leftColor', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		'B17', # HUD
		'B16' if vars.get('time') == 'day' else 'B20', # CAM else N-F
	])

	# Left MFD
	pressMfdButtons('rear', 'left', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		'B14', # A/G RDR
	])

	# Right MFD
	pressMfdButtons('rear', 'right', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		'B12', # TPOD
	])

	# Right MFCD
	pressMfdButtons('rear', 'rightColor', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		# Start programming.
		'B13', # TEWS
	])

	# Ejection seat ... ARM (lever on left forward base of seat)
	pushSeqCmd(dt, 'CNPYSYST.seat_arm_handle_rc', 1)
	# END SET UP BACK SEAT

	# Wait for the INS to finish aligning (total process time minus the difference between now and when the process started).
	pushSeqCmd(dt, 'scriptTimerEnd', name='alignTimer')
	pushSeqCmd(dt, '', '', "INS Aligned")
	# INS knob ... NAV
	pushSeqCmd(dt, 'INS.ins_knob', 3) # 0 = OFF, 1 = STORE, 2 = GC, 3 = NAV
	pushSeqCmd(dt, 'scriptSpeech', "INS aiignment is complete.")

	# NOTE Should be done after INS alignement is complete.
	# BRAKEHOLD switch ... OFF (right lower instrument panel)
	pushSeqCmd(dt, 'LGS.park_brake_sw', 0)

	# VMAX switch ... ON (fork change).  The guard is left open: closing it would push the switch back off.
	pushSeqCmd(dt, 'DEEC.vmax_cover', 1) # Guard ... open
	pushSeqCmd(dt, 'DEEC.vmax_sw', 1) # VMAX ... ON

	pushModernF15ePanel(pushSeqCmd, dt)

	pushSeqCmd(dt, 'scriptSpeech', "Manual steps remaining: Set up armament page.  Set laser code.  Set lights.  Tune radios.")

	return seq


###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
def HotStart(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.225 # Fork change (user, 2026-12-17): 25% shorter than the original 0.3 s between commands

	pushSeqCmd = helper.makePushSeqCmd(seq)

	pushSeqCmd(0, '', '', "Running Hot Start sequence")

	# Set lights
	if vars.get('time') == 'day':
		# Internal lights:
		# Front console lights
		pushSeqCmd(dt, 'INTLT.console_lt_knob', 1.0)
		# Rear console lights
		pushSeqCmd(dt, 'INTLT.rc_console_lt_knob', 1.0)
		# Front instrument panel lights
		pushSeqCmd(dt, 'INTLT.inst_pnl_lt_knob', 1.0)
		# Rear instrument panel lights
		pushSeqCmd(dt, 'INTLT.rc_inst_pnl_lt_knob', 1.0)
		# Front day/night mode
		pushSeqCmd(dt, 'INTLT.daynite_mode_sw', 1) # 0 = NIGHT, 1 = DAY
		# Rear day/night mode
		pushSeqCmd(dt, 'INTLT.rc_daynite_mode_sw', 1) # 0 = NIGHT, 1 = DAY
		# HUD ... ON and brightness as desired (knob on UFC)
		pushSeqCmd(dt, 'HUDCTRL.HUD_BRT_Knob', 1.0)
		# HUD day/night mode
		pushSeqCmd(dt, 'HUDCTRL.HUD_MODE_Switch', 0) # 0 = DAY, 1 = AUTO, 2 = NIGHT??
		# Front UFC brightness ... As desired (knob on UFC)
		pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_BRT_CTRL', 1.0)
		# Front Gauges/UFC backlights
		pushSeqCmd(dt, 'INTLT.ufc_bcklt_br_knob', 1.0)
		# Rear UFC brightness ... As desired (knob on UFC)
		pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_BRT_CTRL', 1.0)
		# Rear Gauges/UFC backlights
		pushSeqCmd(dt, 'INTLT.rc_ufc_bcklt_br_knob', 1.0)

		# External lights:
		# Anti-collision light
		pushSeqCmd(dt, 'EXTLT.anticoll_lt_sw', 0)
		# Formation lights
		pushSeqCmd(dt, 'EXTLT.formation_lt_knob', 0)
		# Position lights
		pushSeqCmd(dt, 'EXTLT.pos_lt_knob', 0)
		# Tail flood lights
		pushSeqCmd(dt, 'EXTLT.vert_tail_lt_sw', 0)
	else:
		# Internal lights:
		# Front console lights
		pushSeqCmd(dt, 'INTLT.console_lt_knob', 0.5)
		# Rear console lights
		pushSeqCmd(dt, 'INTLT.rc_console_lt_knob', 0.5)
		# Front instrument panel lights
		pushSeqCmd(dt, 'INTLT.inst_pnl_lt_knob', 0.5)
		# Rear instrument panel lights
		pushSeqCmd(dt, 'INTLT.rc_inst_pnl_lt_knob', 0.5)
		# Front day/night mode
		pushSeqCmd(dt, 'INTLT.daynite_mode_sw', 0) # 0 = NIGHT, 1 = DAY
		# Rear day/night mode
		pushSeqCmd(dt, 'INTLT.rc_daynite_mode_sw', 0) # 0 = NIGHT, 1 = DAY
		# HUD ... ON and brightness as desired (knob on UFC)
		pushSeqCmd(dt, 'HUDCTRL.HUD_BRT_Knob', 0.5)
		# HUD day/night mode
		pushSeqCmd(dt, 'HUDCTRL.HUD_MODE_Switch', 2) # 0 = DAY, 1 = AUTO, 2 = NIGHT??
		# Front UFC brightness ... As desired (knob on UFC)
		pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_BRT_CTRL', 0.5)
		# Front Gauges/UFC backlights
		pushSeqCmd(dt, 'INTLT.ufc_bcklt_br_knob', 0.5)
		# Rear UFC brightness ... As desired (knob on UFC)
		pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_BRT_CTRL', 0.5)
		# Rear Gauges/UFC backlights
		pushSeqCmd(dt, 'INTLT.rc_ufc_bcklt_br_knob', 0.5)

		# External lights:
		# Anti-collision light
		pushSeqCmd(dt, 'EXTLT.anticoll_lt_sw', 0)
		# Formation lights
		pushSeqCmd(dt, 'EXTLT.formation_lt_knob', 0)
		# Position lights
		pushSeqCmd(dt, 'EXTLT.pos_lt_knob', 0)
		# Tail flood lights
		pushSeqCmd(dt, 'EXTLT.vert_tail_lt_sw', 0)

	# Air conditioner ... MIN
	pushSeqCmd(dt, 'ECS.airco_max_norm_min_sw', 0) # 0 = MIN, 1 = NORM, 2 = MAX

	# Radio volumes
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_VOL_R1', 1.0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_VOL_R2', 1.0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_VOL_R3', 1.0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_VOL_R4', 1.0)

	# IFF mode ... 4A
	pushSeqCmd(dt, 'IFF_TRN.mode_sw', 1)

	# IFF reply switch ... LIGHT
	pushSeqCmd(dt, 'IFF_TRN.rec_sw', 2)

	# Auto Fly Up switch
	pushSeqCmd(dt, 'TFR.flyup_cover', 1) # Cover open
	pushSeqCmd(dt, 'TFR.flyup_sw', 1) # 0 = ARMED (down), 1 = DISARMED (up)
	pushSeqCmd(dt, 'TFR.flyup_cover', 0) # Cover close

	# RADAR switch ... ON (radar will stay off while weight-on-wheels) (left console middle, behind throttle)
	pushSeqCmd(dt, 'AN_APG70.rdr_power_sw', 2) # 0 = OFF, 1 = STBY, 2 = ON, 3 = EMERG

	# NCTR switch ... ON
	pushSeqCmd(dt, 'AN_APG70.nctr_sw', 1)

	# NAV FLIR switch ... ON (turns on NAV FLIR for use in both MFD and HUD) (left console middle, behind throttle)
	pushSeqCmd(dt, 'NAVPOD.nav_flir_sw', 2) # 0 = OFF, 1 = STBY, 2 = ON
	# NAV FLIR GAIN/BRIGHTNESS knob ... As desired (left console middle)
	# TODO, not sure if needed

	# JTIDS knob ... NORM (left console middle, behind throttle)
	pushSeqCmd(dt, 'RDRCTRL_AA.jtids_knob', 2) # 0 = OFF, 1 = POLL, 2 = NORM, 3 = SIL, 4 = HOLD

	# Fuel totalizer ... EXT WNG
	pushSeqCmd(dt, 'FLINST.fuelqty_totalizer', 3) # 0 = FEED, 1 = INTL WNG, 2 = TANK 1, 3 = EXT WNG, 4 = EXT CTR, 5 = CONF TANK??

	# BINGO fuel knob is left where the pilot has it (fork change, user 2026-12-22).

	# Add UFC DATA to HUD
	# Return to MENU 1 screen from anywhere with DATA, MENU.  Go to DATA 1 screen from anywhere with MENU, DATA.
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_DATA', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_DATA', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_9', 1) # Radar alt in HUD
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_9', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_3', 1) # TAS in HUD
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_3', 0)
	# Return to MENU 1.
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 0)
	# Disable LAW
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_1', 1) # LAW
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_1', 0)

	# Set Radio 2 MAN-AM mode ON
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_6', 1) # Radio 2
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_6', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_9', 1) # MAN-AM
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_9', 0)
	# Return to MENU 1.
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 0)

	# Set up IFF
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_3', 1) # IFF
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_3', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_9', 1) # MC (Mode C/Charlie, adds pressure altitude to your Mode 3 transmissions)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_9', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_7', 1) # AAI SLV
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_7', 0)
	# Return to MENU 1.
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 0)

	# Set up AAI/EID interrogation
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_8', 1) # AAI/EID page
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_8', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_7', 1) # AUTO ID (first press sets to STT)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_7', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_7', 1) # AUTO ID (second press sets to PDT (which includes STT))
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_7', 0)
	# Return to MENU 1.
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 0)

	# PROGRAM MFDS
	def pressMfdButtons(frontRear, mfd, buttons):
		frontPrefixes = {
			'left': 'MPD_FLEFT',
			'right': 'MPD_FRIGHT',
			'center': 'MPCD_FCENTER',
		}
		rearPrefixes = {
			'leftColor': 'MPCD_RLEFT',
			'left': 'MPD_RLEFT',
			'right': 'MPD_RRIGHT',
			'rightColor': 'MPCD_RRIGHT',
		}

		for button in buttons:
			if frontRear == 'front':
				device = frontPrefixes[mfd]
			elif frontRear == 'rear':
				device = rearPrefixes[mfd]

			# If it's the POWER button, 0 is on and 1 is back to middle position.
			if button == 'PW':
				# 0 = ON, 1 = middle, 2 = OFF
				pushSeqCmd(dt, device + '.Switch_Power', 0) # ON
				pushSeqCmd(dt, device + '.Switch_Power', 1) # middle
			# Else it's a regular button where 1 is press and 0 is release.
			else:
				btnNum = int(button[1:])
				btnName = device + f'.Button_{btnNum:02d}'
				pushSeqCmd(dt, btnName, 1) # Press
				pushSeqCmd(dt, btnName, 0) # Release

	# Left MFD
	pressMfdButtons('front', 'left', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		# Start programming.
		'B6', # PROG
		'B15', # A/A RDR
		'B14', # A/G RDR
		'B12', # TPOD
		# End programming.
		'B6', #PROG
	])

	# Right MFD
	pressMfdButtons('front', 'right', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		# Start programming.
		'B6', # PROG
		'B12', # TPOD
		'B3', # HSI
		'B4', # TF
		# End programming.
		'B6', # PROG
	])

	# Center MFD
	pressMfdButtons('front', 'center', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		# Start programming.
		'B6', # PROG
		'B5', # TSD
		'B3', # HSI
		'B2', # ARMT
		# End programming.
		'B6', # PROG
		# END PROGRAM MFDS
	])

	# Set up TF radar on Right MFD
	pressMfdButtons('front', 'right', [
		# Start programming.
		'B4', # TF
		'B10', # VLC
		'B1', # 100
		'B5', # SOFT toggle to HARD
		'B11', # M, return to menu
	])

	# Master Arm ... ON
	pushSeqCmd(dt, 'PACS.Master_Arm_SW', 1)

	# SET UP BACK SEAT
	# Radio volumes
	pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_VOL_R1', 1.0)
	pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_VOL_R2', 1.0)
	pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_VOL_R3', 1.0)
	pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_VOL_R4', 1.0)
	# TGT FLIR switch ... ON (left console middle, behind left hand controller)
	pushSeqCmd(dt, 'TGPCTRL.tpod_pwr_sw', 2) # 0 = OFF, 1 = STBY, 2 = ON
	# LASER switch ... ARM (left console middle, behind left hand controller)
	pushSeqCmd(dt, 'TGPCTRL.tpod_laser_sw', 1) # 0 = SAFE, 1 = ARM
	# RWR/ICS mode switch ... COMBAT
	pushSeqCmd(dt, 'TEWS.rwr_ics_mode_sw', 1) # 0 = TRNG, 1 = COMBAT
	# ICS operational mode switch ... AUTO
	pushSeqCmd(dt, 'EWS_JMR.ics_mode_sw', 1) # 0 = STBY, 1 = AUTO, 2 = MAN
	# CMD MODE knob ... AUTO (user, 2026-12-17), as the cold start sets it
	pushSeqCmd(dt, 'EWS_CMD.cmd_mode_knob', 4) # 0 = OFF, 1 = STBY, 2 = MAN ONLY, 3 = SEMIAUTO, 4 = AUTO
	# MIC switch ... ON
	pushSeqCmd(dt, 'ICS.cmd_3427', 1)

	# ICS power switch ... ON
	pushSeqCmd(dt, 'EWS_JMR.ics_power_sw', 1)

	# Left MFCD
	pressMfdButtons('rear', 'leftColor', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		'B17', # HUD
		'B16' if vars.get('time') == 'day' else 'B20', # CAM else N-F
	])

	# Left MFD
	pressMfdButtons('rear', 'left', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		'B14', # A/G RDR
	])

	# Right MFD
	pressMfdButtons('rear', 'right', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		'B12', # TPOD
	])

	# Right MFCD
	pressMfdButtons('rear', 'rightColor', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		# Start programming.
		'B13', # TEWS
	])
	# END SET UP BACK SEAT

	pushModernF15ePanel(pushSeqCmd, dt)

	pushSeqCmd(dt, 'scriptSpeech', "Manual steps remaining: Set up armament page.  Set laser code.  Set lights.  Tune radios.")

	return seq


###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
def AirStart(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3

	pushSeqCmd = helper.makePushSeqCmd(seq)

	pushSeqCmd(0, '', '', "Running Air Start sequence")

	# Set lights
	if vars.get('time') == 'day':
		# Internal lights:
		# Front console lights
		pushSeqCmd(dt, 'INTLT.console_lt_knob', 1.0)
		# Rear console lights
		pushSeqCmd(dt, 'INTLT.rc_console_lt_knob', 1.0)
		# Front instrument panel lights
		pushSeqCmd(dt, 'INTLT.inst_pnl_lt_knob', 1.0)
		# Rear instrument panel lights
		pushSeqCmd(dt, 'INTLT.rc_inst_pnl_lt_knob', 1.0)
		# Front day/night mode
		pushSeqCmd(dt, 'INTLT.daynite_mode_sw', 1) # 0 = NIGHT, 1 = DAY
		# Rear day/night mode
		pushSeqCmd(dt, 'INTLT.rc_daynite_mode_sw', 1) # 0 = NIGHT, 1 = DAY
		# HUD ... ON and brightness as desired (knob on UFC)
		pushSeqCmd(dt, 'HUDCTRL.HUD_BRT_Knob', 1.0)
		# HUD day/night mode
		pushSeqCmd(dt, 'HUDCTRL.HUD_MODE_Switch', 0) # 0 = DAY, 1 = AUTO, 2 = NIGHT??
		# Front UFC brightness ... As desired (knob on UFC)
		pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_BRT_CTRL', 1.0)
		# Front Gauges/UFC backlights
		pushSeqCmd(dt, 'INTLT.ufc_bcklt_br_knob', 1.0)
		# Rear UFC brightness ... As desired (knob on UFC)
		pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_BRT_CTRL', 1.0)
		# Rear Gauges/UFC backlights
		pushSeqCmd(dt, 'INTLT.rc_ufc_bcklt_br_knob', 1.0)

		# External lights:
		# Anti-collision light
		pushSeqCmd(dt, 'EXTLT.anticoll_lt_sw', 0)
		# Formation lights
		pushSeqCmd(dt, 'EXTLT.formation_lt_knob', 0)
		# Position lights
		pushSeqCmd(dt, 'EXTLT.pos_lt_knob', 0)
		# Tail flood lights
		pushSeqCmd(dt, 'EXTLT.vert_tail_lt_sw', 0)
	else:
		# Internal lights:
		# Front console lights
		pushSeqCmd(dt, 'INTLT.console_lt_knob', 0.5)
		# Rear console lights
		pushSeqCmd(dt, 'INTLT.rc_console_lt_knob', 0.5)
		# Front instrument panel lights
		pushSeqCmd(dt, 'INTLT.inst_pnl_lt_knob', 0.5)
		# Rear instrument panel lights
		pushSeqCmd(dt, 'INTLT.rc_inst_pnl_lt_knob', 0.5)
		# Front day/night mode
		pushSeqCmd(dt, 'INTLT.daynite_mode_sw', 0) # 0 = NIGHT, 1 = DAY
		# Rear day/night mode
		pushSeqCmd(dt, 'INTLT.rc_daynite_mode_sw', 0) # 0 = NIGHT, 1 = DAY
		# HUD ... ON and brightness as desired (knob on UFC)
		pushSeqCmd(dt, 'HUDCTRL.HUD_BRT_Knob', 0.5)
		# HUD day/night mode
		pushSeqCmd(dt, 'HUDCTRL.HUD_MODE_Switch', 2) # 0 = DAY, 1 = AUTO, 2 = NIGHT??
		# Front UFC brightness ... As desired (knob on UFC)
		pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_BRT_CTRL', 0.5)
		# Front Gauges/UFC backlights
		pushSeqCmd(dt, 'INTLT.ufc_bcklt_br_knob', 0.5)
		# Rear UFC brightness ... As desired (knob on UFC)
		pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_BRT_CTRL', 0.5)
		# Rear Gauges/UFC backlights
		pushSeqCmd(dt, 'INTLT.rc_ufc_bcklt_br_knob', 0.5)

		# External lights:
		# Anti-collision light
		pushSeqCmd(dt, 'EXTLT.anticoll_lt_sw', 0)
		# Formation lights
		pushSeqCmd(dt, 'EXTLT.formation_lt_knob', 0)
		# Position lights
		pushSeqCmd(dt, 'EXTLT.pos_lt_knob', 0)
		# Tail flood lights
		pushSeqCmd(dt, 'EXTLT.vert_tail_lt_sw', 0)

	# Air conditioner ... MIN
	pushSeqCmd(dt, 'ECS.airco_max_norm_min_sw', 0) # 0 = MIN, 1 = NORM, 2 = MAX

	# Radio volumes
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_VOL_R1', 1.0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_VOL_R2', 1.0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_VOL_R3', 1.0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_VOL_R4', 1.0)

	# IFF mode ... 4A
	pushSeqCmd(dt, 'IFF_TRN.mode_sw', 1)

	# IFF reply switch ... LIGHT
	pushSeqCmd(dt, 'IFF_TRN.rec_sw', 2)

	# Auto Fly Up switch
	pushSeqCmd(dt, 'TFR.flyup_cover', 1) # Cover open
	pushSeqCmd(dt, 'TFR.flyup_sw', 1) # 0 = ARMED (down), 1 = DISARMED (up)
	pushSeqCmd(dt, 'TFR.flyup_cover', 0) # Cover close

	# NCTR switch ... ON
	pushSeqCmd(dt, 'AN_APG70.nctr_sw', 1)

	# JTIDS knob ... NORM (left console middle, behind throttle)
	pushSeqCmd(dt, 'RDRCTRL_AA.jtids_knob', 2) # 0 = OFF, 1 = POLL, 2 = NORM, 3 = SIL, 4 = HOLD

	# Fuel totalizer ... EXT WNG
	pushSeqCmd(dt, 'FLINST.fuelqty_totalizer', 3) # 0 = FEED, 1 = INTL WNG, 2 = TANK 1, 3 = EXT WNG, 4 = EXT CTR, 5 = CONF TANK, not sure if BIT is selectable??

	# BINGO fuel ... As desired (4000 lbs is a good default??) (right lower instrument panel, knob on fuel gauge)
	for i in range(40):
		pushSeqCmd(dt / 5, 'FLINST.cmd_3385', 0.04884) # Same 40 knob steps, sent 5x faster (fork change)

	# Add UFC DATA to HUD
	# Return to MENU 1 screen from anywhere with DATA, MENU.  Go to DATA 1 screen from anywhere with MENU, DATA.
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_DATA', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_DATA', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_9', 1) # Radar alt in HUD
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_9', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_3', 1) # TAS in HUD
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_3', 0)
	# Return to MENU 1.
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 0)
	# Disable LAW
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_1', 1) # LAW
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_1', 0)

	# Set Radio 2 MAN-AM mode ON
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_6', 1) # Radio 2
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_6', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_9', 1) # MAN-AM
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_9', 0)
	# Return to MENU 1.
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 0)

	# Set up IFF
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_3', 1) # IFF
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_3', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_9', 1) # MC (Mode C/Charlie, adds pressure altitude to your Mode 3 transmissions)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_9', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_7', 1) # AAI SLV
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_7', 0)
	# Return to MENU 1.
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 0)

	# Set up AAI/EID interrogation
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_8', 1) # AAI/EID page
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_8', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_7', 1) # AUTO ID (first press sets to STT)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_7', 0)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_7', 1) # AUTO ID (second press sets to PDT (which includes STT))
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_PB_7', 0)
	# Return to MENU 1.
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 1)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_MENU', 0)

	# PROGRAM MFDS
	def pressMfdButtons(frontRear, mfd, buttons):
		frontPrefixes = {
			'left': 'MPD_FLEFT',
			'right': 'MPD_FRIGHT',
			'center': 'MPCD_FCENTER',
		}
		rearPrefixes = {
			'leftColor': 'MPCD_RLEFT',
			'left': 'MPD_RLEFT',
			'right': 'MPD_RRIGHT',
			'rightColor': 'MPCD_RRIGHT',
		}

		for button in buttons:
			if frontRear == 'front':
				device = frontPrefixes[mfd]
			elif frontRear == 'rear':
				device = rearPrefixes[mfd]

			# If it's the POWER button, 0 is on and 1 is back to middle position.
			if button == 'PW':
				# 0 = ON, 1 = middle, 2 = OFF
				pushSeqCmd(dt, device + '.Switch_Power', 0) # ON
				pushSeqCmd(dt, device + '.Switch_Power', 1) # middle
			# Else it's a regular button where 1 is press and 0 is release.
			else:
				btnNum = int(button[1:])
				btnName = device + f'.Button_{btnNum:02d}'
				pushSeqCmd(dt, btnName, 1) # Press
				pushSeqCmd(dt, btnName, 0) # Release

	# Left MFD
	pressMfdButtons('front', 'left', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		# Start programming.
		'B6', # PROG
		'B15', # A/A RDR
		'B14', # A/G RDR
		'B12', # TPOD
		# End programming.
		'B6', #PROG
	])

	# Right MFD
	pressMfdButtons('front', 'right', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		# Start programming.
		'B6', # PROG
		'B12', # TPOD
		'B3', # HSI
		'B4', # TF
		# End programming.
		'B6', # PROG
	])

	# Center MFD
	pressMfdButtons('front', 'center', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		# Start programming.
		'B6', # PROG
		'B5', # TSD
		'B3', # HSI
		'B2', # ARMT
		# End programming.
		'B6', # PROG
		# END PROGRAM MFDS
	])

	# Set up TF radar on Right MFD
	pressMfdButtons('front', 'right', [
		# Start programming.
		'B4', # TF
		'B10', # VLC
		'B1', # 100
		'B5', # SOFT toggle to HARD
		'B11', # M, return to menu
	])

	# Master Arm ... ON
	pushSeqCmd(dt, 'PACS.Master_Arm_SW', 1)

	# SET UP BACK SEAT
	# Radio volumes
	pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_VOL_R1', 1.0)
	pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_VOL_R2', 1.0)
	pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_VOL_R3', 1.0)
	pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_VOL_R4', 1.0)

	# RWR/ICS mode switch ... COMBAT
	pushSeqCmd(dt, 'TEWS.rwr_ics_mode_sw', 1) # 0 = TRNG, 1 = COMBAT
	# ICS operational mode switch ... AUTO
	pushSeqCmd(dt, 'EWS_JMR.ics_mode_sw', 1) # 0 = STBY, 1 = AUTO, 2 = MAN
	# MIC switch ... ON
	pushSeqCmd(dt, 'ICS.cmd_3427', 1)

	# Left MFCD
	pressMfdButtons('rear', 'leftColor', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		'B17', # HUD
		'B16' if vars.get('time') == 'day' else 'B20', # CAM else N-F
	])

	# Left MFD
	pressMfdButtons('rear', 'left', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		'B14', # A/G RDR
	])

	# Right MFD
	pressMfdButtons('rear', 'right', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		'B12', # TPOD
	])

	# Right MFCD
	pressMfdButtons('rear', 'rightColor', [
		# Return to MENU 1 page from anywhere with Power switch ON.
		'PW', # POWER ON
		# Start programming.
		'B13', # TEWS
	])
	# END SET UP BACK SEAT

	pushModernF15ePanel(pushSeqCmd, dt)

	return seq


###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
###############################################################################
# Fork addition (user, 2026-12-18): where each switch and knob sat in a freshly spawned cold F-15E (the whole recording is config/F-15E-cold-cockpit-snapshot.json).
# Shutdown puts them back as its last step, so the cockpit ends the way a cold jet starts.  Switch values are position indexes.  Knob values are 0..1 of the knob's travel: the light knobs that stop at 0.75 sit at 0.33 cold, which is 0.44 of their travel (sending 0.33 left them at 0.25, 2026-12-18).
# Left out on purpose: emergency, jettison, fire, nuclear and ejection controls, canopy, gear, hook, parking brake, seats, trim, engine masters, push buttons and keys, the display rocker switches, laser code and radio presets.
F15E_COLD_POSITIONS = {
	'AFSS': {
		'fuel_AIR_sw': 0, # A/R Slipway
		'fuel_ext_trfr_sw': 0, # External Fuel Transfer
		'fueltrnfr_cft_sw': 1, # Fuel Control: Conformal Tanks
		'fueltrnfr_ctr_sw': 1, # Fuel Control: Centerline Tank
		'fueltrnfr_wing_sw': 1, # Fuel Control: Wing Tanks
	},
	'AN_APG70': {
		'nctr_sw': 0, # NCTR AUTO EID Enable Switch
		'rdr_power_sw': 0, # Radar Mode Selector
	},
	'CARA': {
		'rdr_alt_sw': 0, # Radar Altitude Switch
	},
	'DEEC': {
		'left_eng_ctrl_sw': 0, # Left Engine Control Switch
		'left_eng_master_cover': 0, # Left Engine Master Switch Cover
		'left_inlet_sw': 1, # Left Inlet Ramp Switch
		'right_eng_ctrl_sw': 0, # Right Engine Control Switch
		'right_eng_master_cover': 0, # Right Engine Master Switch Cover
		'right_inlet_sw': 1, # Right Inlet Ramp Switch
		'vmax_cover': 0, # VMAX Switch cover
		'vmax_sw': 0, # VMAX Switch
	},
	'ECS': {
		'airco_auto_man_off_sw': 0, # Air Conditiong Auto/Manual/Off
		'airco_eng_knob': 2, # Air Conditioning Source
		'airco_max_norm_min_sw': 1, # Air Conditiong Max/Norm/Min
		'anti_fog_sw': 1, # Anti-Fog
		'cmd_3572': 0, # Oxygen 100%/Normal Switch
		'cmd_3573': 0, # Oxygen Supply/Mode Control Switch
		'eng_heat_sw': 1, # Engine Heat Switch
		'oxy_100_norm_sw': 0, # Oxygen 100%/Normal Switch
		'oxy_pbg_on_off_sw': 0, # Oxygen Supply/Mode Control Switch
		'pitot_heat_sw': 0, # Pitot Heat Switch
		'windshield_anti_ice_sw': 0, # Windshield Anti-ice Switch
	},
	'EPSS': {
		'generator_left_sw': 0, # Left Generator
		'generator_right_sw': 0, # Right Generator
		'gnd_pwr_1_sw': 1, # Ground Power 1 Switch
		'gnd_pwr_2_sw': 0, # Ground Power 2 Switch
		'gnd_pwr_3_sw': 0, # Ground Power 3 Switch
		'gnd_pwr_4_sw': 0, # Ground Power 4 Switch
		'ground_power_sw': 0, # External Power Switch
		'mpdp_A1U_sw': 1, # MPDP/A1U Switch
		'pacs_sw': 1, # PACS Switch
		'starter_gen_sw': 0, # Jet Starter
	},
	'EWS_CMD': {
		'cmd_disp_sel_sw': 1, # CMD Dispenser Selection Switch FLARE/BOTH/CHAFF
		'cmd_mode_knob': 0, # CMD Operational Mode OFF/STBY/MAN/SEMI/AUTO
	},
	'EWS_JMR': {
		'ics_mode_sw': 0, # ICS Operational Mode Switch STBY/AUTO/MAN
		'ics_power_sw': 0, # ICS ON/OFF Switch
		'ics_set1_sw': 0, # ICS SET 1 MAN/AUTO Switch
		'ics_set2_sw': 0, # ICS SET 2 MAN/AUTO Switch
		'ics_set3_sw': 0, # ICS SET 3 MAN/AUTO Switch
		'pods_mode_sw': 0, # ECM PODS Mode Switch XMIT/STBY
	},
	'EXTLT': {
		'anticoll_lt_sw': 0, # Anti Collison Light Switch
		'formation_lt_knob': 0, # Formation Lights Knob
		'ldg_taxi_light_sw': 1, # Landing/Taxi Light Switch
		'pos_lt_knob': 0, # Position Lights Knob
		'vert_tail_lt_sw': 0, # Tail Flood Lights
	},
	'FLCTRL': {
		'cmd_3459': 0, # Flaps Control Switch
		'pitch_ratio_sw': 1, # Pitch Ratio switch
		'roll_ratio_sw': 1, # Roll Ratio Switch
	},
	'FLINST': {
		'cmd_3430': 0, # Cypher Text Switch
		'cmd_3511': 0, # UHF Antenna Switch
		'cmd_3512': 0, # VHF Antenna Switch
		'ewws_cover': 0, # EWWS Enable Switch Cover
		'ewws_sw': 0, # EWWS Enable Switch
		'rc_crypto_sw': 1, # Crypto Switch
		'rc_tone_sw': 0, # Tone Switch
		'tone_sw': 0, # Tone Switch
	},
	'HUDCTRL': {
		'HUD_MODE_Switch': 0, # HUD DAY/AUTO/NIGHT Mode Selector
	},
	'ICS': {
		'cmd_3427': 0, # MIC Switch
		'cmd_3509': 0, # MIC Switch
	},
	'IFF_TRN': {
		'cypher_txt_sw': 0, # Cypher Text Switch
		'iff_ant_sel_sw': 1, # IFF Antenna Select Switch
		'master_sw': 1, # IFF Master Switch
		'mode_sw': 1, # IFF Mode Switch
		'rec_sw': 0, # IFF Reply Switch
	},
	'INS': {
		'ins_knob': 0, # INS Knob
	},
	'INTLT': {
		'compass_lt_sw': 0, # Compass Lights
		'daynite_mode_sw': 1, # Day/Night Mode Selector
		'rc_compass_lt_sw': 0, # Compass Lights
		'rc_daynite_mode_sw': 1, # Displays Day/Night Mode Selector
	},
	'LGS': {
		'anti_skid_sw': 2, # Anti Skid Switch
	},
	'NAVPOD': {
		'nav_flir_sw': 0, # Nav FLIR Switch
	},
	'PACS': {
		'Master_Arm_SW': 0, # Master Arm
	},
	'RDRCTRL_AA': {
		'jtids_knob': 0, # JTIDS Knob
	},
	'TEWS': {
		'ewss_power_sw': 0, # EWWS ON/OFF Switch
		'ewss_tone_sw': 1, # EWWS TONE/DEFEAT Switch
		'rwr_ics_mode_sw': 0, # RWR/ICS Mode Switch COMBAT/TRNG
		'rwr_power_sw': 0, # RWR ON/OFF Switch
	},
	'TFR': {
		'cmd_3456': 0, # TF Couple Switch
		'tf_rdr_sw': 0, # Terrain Follow Radar Switch
	},
	'TGPCTRL': {
		'tpod_laser_sw': 0, # TGP Laser Switch SAFE/ARM
		'tpod_pwr_sw': 0, # TGP Power Switch OFF/STBY/ON
	},
}

F15E_COLD_KNOBS = {
	'ECS.airco_cold_hot_knob': 0.33, # Air Conditiong Cold/Hot
	'HUDCTRL.HUD_BRT_Knob': 0, # HUD Brightness Control
	'HUDCTRL.HUD_VIDEO_BRT_Knob': 0, # HUD Video Brightness Control
	'HUDCTRL.HUD_VIDEO_CONT_Knob': 0, # HUD Contrast Control
	'ICS.ics_vol': 0.75, # ICS Volume
	'ICS.rc_ics_vol': 0.75, # ICS Volume
	'ICS.rc_wpn_vol': 1, # WPN Voume
	'ICS.wpn_vol': 1, # WPN Voume
	'ILS.ils_vol': 0, # ILS Volume
	'ILS.rc_ils_vol': 0, # ILS Volume
	'INTLT.chart_lt_knob': 0, # Charts Spot Light
	'INTLT.console_lt_knob': 0, # Console Lights
	'INTLT.flood_lt_knob': 0, # Storm FLood Lights
	'INTLT.inst_pnl_lt_knob': 0.44, # Instruments Panel Lights
	'INTLT.rc_chart_lt_knob': 0, # Chart Panel Lights
	'INTLT.rc_console_lt_knob': 0, # Console Lights
	'INTLT.rc_flood_lt_knob': 0, # Storm FLood Lights
	'INTLT.rc_inst_pnl_lt_knob': 0.44, # Instruments Panel Lights
	'INTLT.rc_ufc_bcklt_br_knob': 0.44, # UFC Panel Backlights
	'INTLT.ufc_bcklt_br_knob': 0.44, # Gauges/UFC Backlights
	'NAVPOD.nav_flir_gain_knob': 0.5, # Nav FLIR Gain
	'NAVPOD.nav_flir_gain_level': 0.7, # Nav FLIR Level
	'TACAN.rc_tacan_vol': 0, # TACAN Volume
	'TACAN.tacan_vol': 0, # TACAN Volume
	'TEWS.caution_vol': 0.5, # Caution Volume
	'TEWS.cmd_3601': 0.5, # Caution Volume
	'TEWS.cmd_3602': 0.75, # Launch Volume
	'TEWS.launch_vol': 0.75, # Launch Volume
	'TGPCTRL.tpod_flir_gain_knob': 0.4, # TGP FLIR Gain
	'TGPCTRL.tpod_flir_level_knob': 0.4, # TGP FLIR Level
	'UFCCTRL_FRONT.UFC_BRT_CTRL': 0, # UFC LCD Brightness
	'UFCCTRL_FRONT.UFC_VOL_R1': 0.1, # UHF Radio 1 Volume
	'UFCCTRL_FRONT.UFC_VOL_R2': 0.1, # UHF Radio 2 Volume
	'UFCCTRL_FRONT.UFC_VOL_R3': 0, # UHF Radio 3 Volume
	'UFCCTRL_FRONT.UFC_VOL_R4': 0, # UHF Radio 4 Volume
	'UFCCTRL_REAR.UFC_BRT_CTRL': 0, # UFC LCD Brightness
	'UFCCTRL_REAR.UFC_VOL_R1': 0.1, # UHF Radio 1 Volume
	'UFCCTRL_REAR.UFC_VOL_R2': 0.1, # UHF Radio 2 Volume
	'UFCCTRL_REAR.UFC_VOL_R3': 0, # UHF Radio 3 Volume
	'UFCCTRL_REAR.UFC_VOL_R4': 0, # UHF Radio 4 Volume
}

def Shutdown(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3

	pushSeqCmd = helper.makePushSeqCmd(seq)

	pushSeqCmd(0, '', '', "Running Shutdown sequence")

	# Canopy ... Open (lever on right canopy rail)
	pushSeqCmd(dt, 'CNPYSYST.cnpy_lever', 0)
	pushSeqCmd(6, 'CNPYSYST.cnpy_lever', 1)

	# Set lights
	# Front console lights
	pushSeqCmd(dt, 'INTLT.console_lt_knob', 0)
	# Rear console lights
	pushSeqCmd(dt, 'INTLT.rc_console_lt_knob', 0)
	# Front instrument panel lights
	pushSeqCmd(dt, 'INTLT.inst_pnl_lt_knob', 0)
	# Rear instrument panel lights
	pushSeqCmd(dt, 'INTLT.rc_inst_pnl_lt_knob', 0)
	# Front day/night mode
	pushSeqCmd(dt, 'INTLT.daynite_mode_sw', 1) # 0 = NIGHT, 1 = DAY
	# Rear day/night mode
	pushSeqCmd(dt, 'INTLT.rc_daynite_mode_sw', 1) # 0 = NIGHT, 1 = DAY
	# HUD ... ON and brightness as desired (knob on UFC)
	pushSeqCmd(dt, 'HUDCTRL.HUD_BRT_Knob', 0)
	# HUD day/night mode
	pushSeqCmd(dt, 'HUDCTRL.HUD_MODE_Switch', 1) # 0 = DAY, 1 = AUTO, 2 = NIGHT??
	# Front UFC brightness ... As desired (knob on UFC)
	pushSeqCmd(dt, 'UFCCTRL_FRONT.UFC_BRT_CTRL', 0)
	# Rear UFC brightness ... As desired (knob on UFC)
	pushSeqCmd(dt, 'UFCCTRL_REAR.UFC_BRT_CTRL', 0)

	# MIC switch ... OFF
	pushSeqCmd(dt, 'ICS.cmd_3509', 0)

	# OXYGEN supply switch ... OFF (right console forward)
	pushSeqCmd(dt, 'ECS.oxy_pbg_on_off_sw', 0)

	# MFDs ... OFF (click the rocker switch on each MFD)
	# 0 = ON, 1 = middle, 2 = OFF
	pushSeqCmd(dt, 'MPD_FLEFT.Switch_Power', 2)
	pushSeqCmd(dt, 'MPD_FLEFT.Switch_Power', 1)
	pushSeqCmd(dt, 'MPD_FRIGHT.Switch_Power', 2)
	pushSeqCmd(dt, 'MPD_FRIGHT.Switch_Power', 1)
	pushSeqCmd(dt, 'MPCD_FCENTER.Switch_Power', 2)
	pushSeqCmd(dt, 'MPCD_FCENTER.Switch_Power', 1)

	# INS ... OFF
	pushSeqCmd(dt, 'INS.ins_knob', 0) # 0 = OFF, 1 = STORE, 2 = GC, 3 = NAV

	# IFF mode ... OFF
	pushSeqCmd(dt, 'IFF_TRN.mode_sw', 0)

	# IFF reply switch ... OFF
	pushSeqCmd(dt, 'IFF_TRN.rec_sw', 0)

	# TF RDR switch ... OFF (left console middle, behind throttle)
	pushSeqCmd(dt, 'TFR.tf_rdr_sw', 0) # 0 = OFF, 1 = STBY, 2 = ON

	# RDR ALT switch ... OFF (left console middle, behind throttle)
	pushSeqCmd(dt, 'CARA.rdr_alt_sw', 0) # 0 = OFF, 1 = ON, 2 = OVERIDE

	# RADAR switch ... OFF (left console middle, behind throttle)
	pushSeqCmd(dt, 'AN_APG70.rdr_power_sw', 0) # 0 = OFF, 1 = STBY, 2 = ON, 3 = EMERG

	# NCTR switch ... OFF
	pushSeqCmd(dt, 'AN_APG70.nctr_sw', 0)

	# NAV FLIR switch ... OFF (left console middle, behind throttle)
	pushSeqCmd(dt, 'NAVPOD.nav_flir_sw', 0) # 0 = OFF, 1 = STBY, 2 = ON
	# NAV FLIR GAIN/BRIGHTNESS knob ... As desired (left console middle)
	# TODO, not sure if needed

	# JTIDS knob ... OFF (left console middle, behind throttle)
	pushSeqCmd(dt, 'RDRCTRL_AA.jtids_knob', 0) # 0 = OFF, 1 = POLL, 2 = NORM, 3 = SIL, 4 = HOLD

	# CAS YAW, ROLL, and PITCH switches ... OFF (left console forward inboard)
	pushSeqCmd(dt, 'FLCTRL.cmd_3452', 0)
	pushSeqCmd(dt, 'FLCTRL.cmd_3453', 0)
	pushSeqCmd(dt, 'FLCTRL.pitch_sw', 0)

	# SAI (Standby Attitude Indicator) ... Cage (left lower instrument panel)
	pushSeqCmd(dt, 'FLINST.art_hor_uncage', 1)
	pushSeqCmd(dt, 'FLINST.art_hor_adj', 1.0)
	pushSeqCmd(dt, 'FLINST.art_hor_uncage', 0)

	# BINGO fuel ... zero (right lower instrument panel, knob on fuel gauge)
	for i in range(40):
		pushSeqCmd(dt / 5, 'FLINST.cmd_3385', -0.1) # Same 40 knob steps, sent 5x faster (fork change)

	# Ejection seat ... SAFE (lever on left forward base of seat)
	pushSeqCmd(dt, 'CNPYSYST.seat_arm_handle', 0)

	# SET UP BACK SEAT
	# All MFDs ... OFF
	# 0 = ON, 1 = middle, 2 = OFF
	pushSeqCmd(dt, 'MPCD_RLEFT.Switch_Power', 2)
	pushSeqCmd(dt, 'MPCD_RLEFT.Switch_Power', 1)
	pushSeqCmd(dt, 'MPD_RLEFT.Switch_Power', 2)
	pushSeqCmd(dt, 'MPD_RLEFT.Switch_Power', 1)
	pushSeqCmd(dt, 'MPD_RRIGHT.Switch_Power', 2)
	pushSeqCmd(dt, 'MPD_RRIGHT.Switch_Power', 1)
	pushSeqCmd(dt, 'MPCD_RRIGHT.Switch_Power', 2)
	pushSeqCmd(dt, 'MPCD_RRIGHT.Switch_Power', 1)
	# SAI (Standby Attitude Indicator) ... Cage (instrument panel center)
	pushSeqCmd(dt, 'FLINST.cmd_3401', 1)
	pushSeqCmd(dt, 'FLINST.rc_art_hor_adj', 1.0)
	pushSeqCmd(dt, 'FLINST.cmd_3401', 0)

	# TGT FLIR switch ... OFF (left console middle, behind left hand controller)
	pushSeqCmd(dt, 'TGPCTRL.tpod_pwr_sw', 0) # 0 = OFF, 1 = STBY, 2 = ON
	# LASER switch ... SAFE (left console middle, behind left hand controller)
	pushSeqCmd(dt, 'TGPCTRL.tpod_laser_sw', 0) # 0 = SAFE, 1 = ARM
	# RWR/ICS mode switch ... TRNG
	pushSeqCmd(dt, 'TEWS.rwr_ics_mode_sw', 0) # 0 = TRNG, 1 = COMBAT
	# ICS operational mode switch ... STBY
	pushSeqCmd(dt, 'EWS_JMR.ics_mode_sw', 0) # 0 = STBY, 1 = AUTO, 2 = MAN
	# MIC switch ... OFF
	pushSeqCmd(dt, 'ICS.cmd_3427', 0)

	# OXYGEN supply switch ... OFF (right console forward, in front of right hand controller)
	pushSeqCmd(dt, 'ECS.cmd_3573', 0)
	# ICS power switch ... OFF
	pushSeqCmd(dt, 'EWS_JMR.ics_power_sw', 0)
	# RWR switch ... OFF (right console middle, behind right hand controller)
	pushSeqCmd(dt, 'TEWS.rwr_power_sw', 0)
	# EWWS switch ... OFF (right console middle, behind right hand controller)
	pushSeqCmd(dt, 'TEWS.ewss_power_sw', 0)
	# CMD MODE knob ... OFF (right console middle)
	pushSeqCmd(dt, 'EWS_CMD.cmd_mode_knob', 0) # 0 = OFF, 1 = STBY, 2 = MAN ONLY, 3 = SEMIAUTO, 4 = AUTO

	# Ejection seat ... SAFE (lever on left forward base of seat)
	pushSeqCmd(dt, 'CNPYSYST.seat_arm_handle_rc', 0)
	# END SET UP BACK SEAT

	# Cut right engine
	# Right throttle to OFF
	pushSeqCmd(dt, 'scriptSimCommand', 'iCommandRightEngineStop') # Right throttle OFF

	# Cut left engine
	# Left throttle to OFF
	pushSeqCmd(dt, 'scriptSimCommand', 'iCommandLeftEngineStop') # Left throttle OFF

	# L and R GEN switches ... OFF
	pushSeqCmd(dt, 'EPSS.generator_left_sw', 0)
	pushSeqCmd(dt, 'EPSS.generator_right_sw', 0)
	# L and R ENG CONTR switches ... OFF (right console forward middle)
	pushSeqCmd(dt, 'DEEC.left_eng_ctrl_sw', 0)
	pushSeqCmd(dt, 'DEEC.right_eng_ctrl_sw', 0)
	#L and R ENG MASTER switches ... OFF (right console forward, black guarded switches)
	pushSeqCmd(dt, 'DEEC.left_eng_master_cover', 1)
	pushSeqCmd(dt, 'DEEC.left_eng_master_sw', 0)
	pushSeqCmd(dt, 'DEEC.left_eng_master_cover', 0)
	pushSeqCmd(dt, 'DEEC.right_eng_master_cover', 1)
	pushSeqCmd(dt, 'DEEC.right_eng_master_sw', 0)
	pushSeqCmd(dt, 'DEEC.right_eng_master_cover', 0)
	# STARTER switch ... OFF (right console forward)
	pushSeqCmd(dt, 'EPSS.starter_gen_sw', 0)
	# AIR COND switch ... OFF (right console forward outboard)
	pushSeqCmd(dt, 'ECS.airco_auto_man_off_sw', 0)
	# L and R INLET switches ... EMERG (left console forward outboard)
	pushSeqCmd(dt, 'DEEC.left_inlet_sw', 1) # 0 = AUTO, 1 = EMERG
	pushSeqCmd(dt, 'DEEC.right_inlet_sw', 1) # 0 = AUTO, 1 = EMERG

	# Fork addition: every remaining switch and knob back to where a cold jet has it (F15E_COLD_POSITIONS, F15E_COLD_KNOBS).
	pushSeqCmd(dt, 'scriptSpeech', 'Resetting the cockpit.')
	for device, positions in F15E_COLD_POSITIONS.items():
		for control, position in positions.items():
			pushSeqCmd(0.03, f'{device}.{control}', position)
	for control, value in F15E_COLD_KNOBS.items():
		pushSeqCmd(0.03, control, value)
	# FLYUP ENABLE switch ... back to its cold position (0 = ARMED) under its cover.  The starts set it to 1, and it was still there after the first shutdown test (2026-12-18).
	pushSeqCmd(dt, 'TFR.flyup_cover', 1)
	pushSeqCmd(dt, 'TFR.flyup_sw', 0)
	pushSeqCmd(dt, 'TFR.flyup_cover', 0)

	pushModernF15ePanel(pushSeqCmd, dt, on=False)

	return seq


###############################################################################
###############################################################################
def LoadRoute(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3

	pushSeqCmd = helper.makePushSeqCmd(seq)

	def pressUfcButton(btn):
		btn = str(btn).upper()
		aliases = {
			'1': 'KEY_A1',
			'2': 'KEY_N2',
			'3': 'KEY_B3',
			'4': 'KEY_W4',
			'5': 'KEY_M5',
			'6': 'KEY_E6',
			'7': 'KEY_7',
			'8': 'KEY_S8',
			'9': 'KEY_C9',
			'0': 'KEY_0',
			'.': 'KEY_DOT',

			# Shifted keypad buttons
			'A': 'KEY_A1',
			'N': 'KEY_N2',
			'B': 'KEY_B3',
			'W': 'KEY_W4',
			'M': 'KEY_M5',
			'E': 'KEY_E6',
			':': 'KEY_7',
			'S': 'KEY_S8',
			'C': 'KEY_C9',
			'-': 'KEY_0',

			# Other buttons
			'DATA' : 'KEY_DATA',
			'MENU' : 'KEY_MENU',
			'SHF' : 'KEY_SHF',
			'CLR' : 'KEY_CLR',

			# OSBs
			'L1': 'B1',
			'L2': 'B2',
			'L3': 'B3',
			'L4': 'B4',
			'L5': 'B5',
			'R1': 'B10',
			'R2': 'B9',
			'R3': 'B8',
			'R4': 'B7',
			'R5': 'B6',
		}

		ufcKeyMap = {
			'KEY_A1': 'UFCCTRL_FRONT.UFC_KEY_A1',
			'KEY_N2': 'UFCCTRL_FRONT.UFC_KEY_N2',
			'KEY_B3': 'UFCCTRL_FRONT.UFC_KEY_B3',
			'KEY_W4': 'UFCCTRL_FRONT.UFC_KEY_W4',
			'KEY_M5': 'UFCCTRL_FRONT.UFC_KEY_M5',
			'KEY_E6': 'UFCCTRL_FRONT.UFC_KEY_E6',
			'KEY_7': 'UFCCTRL_FRONT.UFC_KEY__7',
			'KEY_S8': 'UFCCTRL_FRONT.UFC_KEY_S8',
			'KEY_C9': 'UFCCTRL_FRONT.UFC_KEY_C9',
			'KEY_0': 'UFCCTRL_FRONT.UFC_KEY__0',
			'KEY_DOT': 'UFCCTRL_FRONT.UFC_DOT',
			'KEY_DATA': 'UFCCTRL_FRONT.UFC_DATA',
			'KEY_MENU': 'UFCCTRL_FRONT.UFC_MENU',
			'KEY_SHF': 'UFCCTRL_FRONT.UFC_SHF',
			'KEY_CLR': 'UFCCTRL_FRONT.UFC_CLEAR',
			'KEY_AP': 'UFCCTRL_FRONT.UFC_A_P',
			'KEY_MARK': 'UFCCTRL_FRONT.UFC_MARK',
			'KEY_IP': 'UFCCTRL_FRONT.UFC_I_P',
			'B1': 'UFCCTRL_FRONT.UFC_PB_1',
			'B2': 'UFCCTRL_FRONT.UFC_PB_2',
			'B3': 'UFCCTRL_FRONT.UFC_PB_3',
			'B4': 'UFCCTRL_FRONT.UFC_PB_4',
			'B5': 'UFCCTRL_FRONT.UFC_PB_5',
			'B6': 'UFCCTRL_FRONT.UFC_PB_6',
			'B7': 'UFCCTRL_FRONT.UFC_PB_7',
			'B8': 'UFCCTRL_FRONT.UFC_PB_8',
			'B9': 'UFCCTRL_FRONT.UFC_PB_9',
			'B10': 'UFCCTRL_FRONT.UFC_PB_0',
		}

		if btn in aliases:
			cmd = aliases[btn]
		else:
			cmd = btn

		canonicalName = ufcKeyMap.get(cmd, 'UFCCTRL_FRONT.' + cmd)
		pushSeqCmd(dt, canonicalName, 1) # Press
		pushSeqCmd(dt, canonicalName, 0) # Release

	def enterUfcSequence(input):
		input = str(input).upper()
		for char in input:
			pressUfcButton(char)

	# Start sequence
	pushSeqCmd(0, '', '', 'Loading waypoints from file')
	routeData = helper.getRouteData(vars.get('routeFile'), vars.get('routeName'))
	if not routeData:
		pushSeqCmd(dt, '', '', 'Route selection cancelled.')
		return seq

	waypoints = routeData['waypoints']
	if not waypoints:
		pushSeqCmd(dt, '', '', 'No waypoints in route.')
		return seq

	# Get the starting waypoint number from the user.
	startingWaypointNumber = vars.get('startingWaypoint')
	if startingWaypointNumber is None or int(startingWaypointNumber) < 1:
		pushSeqCmd(dt, '', '', 'Waypoint entry cancelled.')
		return seq

	pushSeqCmd(dt, 'scriptSpeech', 'Do not use any functions on UFC until waypoint entry is complete.')

	# Start entering waypoints.

	# Clear the scratchpad.
	pressUfcButton('CLR')
	pressUfcButton('CLR')
	# Idempotent path to UFC MENU 1 screen.
	pressUfcButton('DATA')
	pressUfcButton('MENU')
	# Set current waypoint to B to ensure we can enter waypoints starting from any number.
	pressUfcButton('SHF')
	pressUfcButton('B')
	pressUfcButton('R1')
	# Go to waypoint entry screen.
	pressUfcButton('R1')

	currentWaypointNumber = int(startingWaypointNumber)
	waypointCount = len(waypoints)
	for waypointIndex, waypoint in enumerate(waypoints):
		pushSeqCmd(dt, '', '', f'Entering waypoint {waypointIndex + 1}/{waypointCount} as waypoint {currentWaypointNumber}A.')
		# Set waypoint number to currentWaypointNumber.
		enterUfcSequence(currentWaypointNumber)
		pressUfcButton('SHF')
		pressUfcButton('A') # Only using the 'A' route here.
		pressUfcButton('L1')
		# If waypoints should be set as targets, set it as target.
		if vars.get('setAsTargetPoints') == 'yes':
			enterUfcSequence(currentWaypointNumber)
			pressUfcButton('.')
			pressUfcButton('SHF')
			pressUfcButton('A')
			pressUfcButton('L1') # Rename with '.' at the end to set as target.

		latLonDDM = waypoint['latLonDDM']

		# Enter latitude in DDM format.
		# If lat is positive, N; if negative, S.
		if latLonDDM['lat']['deg'] >= 0:
			pressUfcButton('SHF')
			pressUfcButton('N')
		else:
			pressUfcButton('SHF')
			pressUfcButton('S')
		deg = latLonDDM['lat']['deg']
		min = latLonDDM['lat']['min']
		wholeMin, fracMin = str(min).split('.')
		enterUfcSequence(str(deg).zfill(2)) # Pad the degrees with leading zeros to 2 digits.
		enterUfcSequence(wholeMin.zfill(2) + fracMin[0:3].zfill(3)) # Whole mins padded to 2 digits + first 3 decimal places padded to 3 digits, no decimal point.
		pressUfcButton('L2')

		# Enter longitude in DDM format.
		# If lon is positive, E; if negative, W.
		if latLonDDM['lon']['deg'] >= 0:
			pressUfcButton('SHF')
			pressUfcButton('E')
		else:
			pressUfcButton('SHF')
			pressUfcButton('W')
		deg = latLonDDM['lon']['deg']
		min = latLonDDM['lon']['min']
		wholeMin, fracMin = str(min).split('.')
		enterUfcSequence(str(deg).zfill(3)) # Pad the degrees with leading zeros to 3 digits.
		enterUfcSequence(wholeMin.zfill(2) + fracMin[0:3].zfill(3)) # Whole mins padded to 2 digits + first 3 decimal places padded to 3 digits, no decimal point.
		pressUfcButton('L3')

		# Enter altitude in feet.
		if vars.get('altitude') == 'forceGround':
			altFeet = round(waypoint['groundAltFeet'])
		else:
			altFeet = round(waypoint.get('altFeet'))
		enterUfcSequence(altFeet)
		pressUfcButton('R4')

		# If we're not on the last waypoint, increment to the next waypoint.
		if waypointIndex != waypointCount - 1:
			currentWaypointNumber += 1

	# After entry is complete, return to MENU 1.
	pressUfcButton('MENU')

	return seq


###############################################################################
###############################################################################
def LoadScratchpad(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3

	pushSeqCmd = helper.makePushSeqCmd(seq)

	def pressUfcButton(btn):
		btn = str(btn).upper()
		aliases = {
			'1': 'KEY_A1',
			'2': 'KEY_N2',
			'3': 'KEY_B3',
			'4': 'KEY_W4',
			'5': 'KEY_M5',
			'6': 'KEY_E6',
			'7': 'KEY_7',
			'8': 'KEY_S8',
			'9': 'KEY_C9',
			'0': 'KEY_0',
			'.': 'KEY_DOT',

			# Shifted keypad buttons
			'A': 'KEY_A1',
			'N': 'KEY_N2',
			'B': 'KEY_B3',
			'W': 'KEY_W4',
			'M': 'KEY_M5',
			'E': 'KEY_E6',
			':': 'KEY_7',
			'S': 'KEY_S8',
			'C': 'KEY_C9',
			'-': 'KEY_0',

			# Other buttons
			'DATA' : 'KEY_DATA',
			'MENU' : 'KEY_MENU',
			'SHF' : 'KEY_SHF',
			'CLR' : 'KEY_CLR',

			# OSBs
			'L1': 'B1',
			'L2': 'B2',
			'L3': 'B3',
			'L4': 'B4',
			'L5': 'B5',
			'R1': 'B10',
			'R2': 'B9',
			'R3': 'B8',
			'R4': 'B7',
			'R5': 'B6',
		}

		ufcKeyMap = {
			'KEY_A1': 'UFCCTRL_FRONT.UFC_KEY_A1',
			'KEY_N2': 'UFCCTRL_FRONT.UFC_KEY_N2',
			'KEY_B3': 'UFCCTRL_FRONT.UFC_KEY_B3',
			'KEY_W4': 'UFCCTRL_FRONT.UFC_KEY_W4',
			'KEY_M5': 'UFCCTRL_FRONT.UFC_KEY_M5',
			'KEY_E6': 'UFCCTRL_FRONT.UFC_KEY_E6',
			'KEY_7': 'UFCCTRL_FRONT.UFC_KEY__7',
			'KEY_S8': 'UFCCTRL_FRONT.UFC_KEY_S8',
			'KEY_C9': 'UFCCTRL_FRONT.UFC_KEY_C9',
			'KEY_0': 'UFCCTRL_FRONT.UFC_KEY__0',
			'KEY_DOT': 'UFCCTRL_FRONT.UFC_DOT',
			'KEY_DATA': 'UFCCTRL_FRONT.UFC_DATA',
			'KEY_MENU': 'UFCCTRL_FRONT.UFC_MENU',
			'KEY_SHF': 'UFCCTRL_FRONT.UFC_SHF',
			'KEY_CLR': 'UFCCTRL_FRONT.UFC_CLEAR',
			'KEY_AP': 'UFCCTRL_FRONT.UFC_A_P',
			'KEY_MARK': 'UFCCTRL_FRONT.UFC_MARK',
			'KEY_IP': 'UFCCTRL_FRONT.UFC_I_P',
			'B1': 'UFCCTRL_FRONT.UFC_PB_1',
			'B2': 'UFCCTRL_FRONT.UFC_PB_2',
			'B3': 'UFCCTRL_FRONT.UFC_PB_3',
			'B4': 'UFCCTRL_FRONT.UFC_PB_4',
			'B5': 'UFCCTRL_FRONT.UFC_PB_5',
			'B6': 'UFCCTRL_FRONT.UFC_PB_6',
			'B7': 'UFCCTRL_FRONT.UFC_PB_7',
			'B8': 'UFCCTRL_FRONT.UFC_PB_8',
			'B9': 'UFCCTRL_FRONT.UFC_PB_9',
			'B10': 'UFCCTRL_FRONT.UFC_PB_0',
		}

		if btn in aliases:
			cmd = aliases[btn]
		else:
			cmd = btn

		canonicalName = ufcKeyMap.get(cmd, 'UFCCTRL_FRONT.' + cmd)
		pushSeqCmd(dt, canonicalName, 1) # Press
		pushSeqCmd(dt, canonicalName, 0) # Release

	def enterUfcSequence(input):
		input = str(input).upper()
		for char in input:
			pressUfcButton(char)

	# Start sequence
	pushSeqCmd(0, '', '', 'Loading waypoints from file')
	waypoints = helper.getScratchpadData(vars.get('scratchpadFile'))
	if not waypoints:
		pushSeqCmd(dt, 'scriptText', 'No waypoints found.')
		return seq

	# Get the starting waypoint number from the user.
	startingWaypointNumber = vars.get('startingWaypoint')
	if startingWaypointNumber is None or int(startingWaypointNumber) < 1:
		pushSeqCmd(dt, '', '', 'Waypoint entry cancelled.')
		return seq

	pushSeqCmd(dt, 'scriptSpeech', 'Do not use any functions on UFC until waypoint entry is complete.')

	# Start entering waypoints.

	# Clear the scratchpad.
	pressUfcButton('CLR')
	pressUfcButton('CLR')
	# Idempotent path to UFC MENU 1 screen.
	pressUfcButton('DATA')
	pressUfcButton('MENU')
	# Set current waypoint to B to ensure we can enter waypoints starting from any number.
	pressUfcButton('SHF')
	pressUfcButton('B')
	pressUfcButton('R1')
	# Go to waypoint entry screen.
	pressUfcButton('R1')

	currentWaypointNumber = int(startingWaypointNumber)
	waypointCount = len(waypoints)
	for waypointIndex, waypoint in enumerate(waypoints):
		pushSeqCmd(dt, '', '', f'Entering waypoint {waypointIndex + 1}/{waypointCount} as waypoint {currentWaypointNumber}A.')
		# Set waypoint number to currentWaypointNumber.
		enterUfcSequence(currentWaypointNumber)
		pressUfcButton('SHF')
		pressUfcButton('A') # Only using the 'A' route here.
		pressUfcButton('L1')
		# If waypoints should be set as targets, set it as target.
		if vars.get('setAsTargetPoints') == 'yes':
			enterUfcSequence(currentWaypointNumber)
			pressUfcButton('.')
			pressUfcButton('SHF')
			pressUfcButton('A')
			pressUfcButton('L1') # Rename with '.' at the end to set as target.

		latLonDDM = waypoint['latLonDDM']

		# Enter latitude in DDM format.
		# If lat is positive, N; if negative, S.
		if latLonDDM['lat']['deg'] >= 0:
			pressUfcButton('SHF')
			pressUfcButton('N')
		else:
			pressUfcButton('SHF')
			pressUfcButton('S')
		deg = latLonDDM['lat']['deg']
		min = latLonDDM['lat']['min']
		wholeMin, fracMin = str(min).split('.')
		enterUfcSequence(str(deg).zfill(2)) # Pad the degrees with leading zeros to 2 digits.
		enterUfcSequence(wholeMin.zfill(2) + fracMin[0:3].zfill(3)) # Whole mins padded to 2 digits + first 3 decimal places padded to 3 digits, no decimal point.
		pressUfcButton('L2')

		# Enter longitude in DDM format.
		# If lon is positive, E; if negative, W.
		if latLonDDM['lon']['deg'] >= 0:
			pressUfcButton('SHF')
			pressUfcButton('E')
		else:
			pressUfcButton('SHF')
			pressUfcButton('W')
		deg = latLonDDM['lon']['deg']
		min = latLonDDM['lon']['min']
		wholeMin, fracMin = str(min).split('.')
		enterUfcSequence(str(deg).zfill(3)) # Pad the degrees with leading zeros to 3 digits.
		enterUfcSequence(wholeMin.zfill(2) + fracMin[0:3].zfill(3)) # Whole mins padded to 2 digits + first 3 decimal places padded to 3 digits, no decimal point.
		pressUfcButton('L3')

		# Enter altitude in feet.
		if vars.get('altitude') == 'forceGround':
			altFeet = round(waypoint['groundAltFeet'])
		else:
			altFeet = round(waypoint.get('altFeet'))
		enterUfcSequence(altFeet)
		pressUfcButton('R4')

		# If we're not on the last waypoint, increment to the next waypoint.
		if waypointIndex != waypointCount - 1:
			currentWaypointNumber += 1

	# After entry is complete, return to MENU 1.
	pressUfcButton('MENU')

	return seq
