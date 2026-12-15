# Return a Dictionary of script data.  The 'scripts' key is a list of scripts that users will be selecting from.  Each script has an associated 'function', which is the name of the function in this file that will be called to generate the command sequence, and a dictionary of 'vars' that the user will be prompted to choose from before running the script, and will be passed into the sequence generating function.
def getScriptData():
	return {
		'moduleName': 'F-4E-45MC',
		'scripts': [
			{
				'name': 'Cold Start With Jester',
				'function': 'ColdStartWithJester',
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
							'bath': 'BATH',
							'full': 'Full',
						},
					},
					'engineStart': {
						'label': 'Engine Start',
						'options': {
							'external': 'External Air',
							'cartridge': 'Cartridge',
						},
					},
				},
			},
			{
				'name': 'Cold Start No Jester',
				'function': 'ColdStartNoJester',
				'autoSelectHook': 'Cold Start',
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
							'bath': 'BATH',
							'full': 'Full',
						},
					},
					'engineStart': {
						'label': 'Engine Start',
						'options': {
							'external': 'External Air',
							'cartridge': 'Cartridge',
						},
					},
				},
			},
			{
				'name': 'Auto Start (run after auto start is complete)',
				'function': 'AutoStart',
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
				'vars': {
					'method': {
						'label': 'Method',
						'options': {
							'module': 'Module auto stop (Heatblur)',
							'checklist': 'Manual checklist',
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
			#		'alignment': {
			#			'label': 'Alignment',
			#			'options': {
			#				'bath': 'BATH',
			#				'full': 'Full',
			#			},
			#		},
			#	},
			#},
			#{
			#	'name': 'Jester Command Test',
			#	'function': 'JesterCommandTest',
			#	'vars': {
			#		'time': {
			#			'label': 'Time',
			#			'options': {
			#				'day': 'Day',
			#				'night': 'Night',
			#			},
			#		},
			#		'alignment': {
			#			'label': 'Alignment',
			#			'options': {
			#				'bath': 'BATH',
			#				'full': 'Full',
			#			},
			#		},
			#	},
			#},
		],
	}

def getInfo():
	return """"""

# Returns 0-65535 scaled by multiple (0-1), eg for 50% call int16(0.5)
def int16(mult = 1):
	int16 = 65535
	return int(mult * int16)

# Fork addition: is the F-4E Modern Avionics mod installed with its radar component?  (User's mod, 2026-12-09.)
# The mod replaces the radar and RWR with its own devices: it keeps the stock radar transmitter switched off, redraws the stock knobs itself and holds the Interlock switch,
# so the stock radar power, screen and RWR knob commands do nothing visible.  Its own devices take the same settings through the MODERN_F4E.* controls
# (added to config/controlMappings/F-4E-45MC.json).  Detected by the mod's components.lua under Saved Games\DCS*\Scripts\F4ModernAvionics.
def modernAvionicsRadar():
	try:
		import glob, os
		for path in glob.glob(os.path.join(os.path.expanduser('~'), 'Saved Games', 'DCS*', 'Scripts', 'F4ModernAvionics', 'components.lua')):
			with open(path, 'r', errors='ignore') as components:
				if 'radar=true' in components.read().replace(' ', ''):
					return True
	except Exception:
		pass
	return False


# Fork addition (user, 2026-12-14): what the Modern Avionics mod needs at the end of both cold starts and the hot start.  Nothing is sent without the mod.
def pushModernAvionicsHud(pushSeqCmd, dt):
	if modernAvionicsRadar():
		# WSO radar power knob ... all the way up (EMER, the last position).  The user found the mod's radar does not work with the knob lower than that.
		pushSeqCmd(dt, 'MODERN_F4E.RADAR_POWER', 1.0) # 0 = OFF, 0.25 = TEST, 0.5 = STBY, 0.75 = OPR, 1 = EMER
		# Every light knob around the WSO's radar scope ... fully up, sent to the mod's display device as absolute 0..1 values (user, 2026-12-14).
		for knob in ('SCREEN_BRIGHTNESS', 'SCREEN_CONTRAST', 'RANGE_CURSOR_BRIGHTNESS', 'OFFSET_CURSOR_BRIGHTNESS', 'GRID_BRIGHTNESS', 'SCALE_BRIGHTNESS'):
			pushSeqCmd(dt, f'MODERN_F4E.{knob}', 1.0)


# Fork addition: hand countermeasures dispensing to Jester (he only drops chaff and flares once this is set).  Used by both cold starts and the hot start (user, 2026-12-11).
def pushJesterCountermeasures(pushSeqCmd, dt):
	# Jester controls countermeasures dispensing.  There's no direct Jester command for this, so drive the wheel: Crew Contract (6) > Countermeasures Dispensing (4), a Manual/Jester selector.
	# From a cold start the selector is on Manual, so one step clockwise (E) lands on Jester, then W selects it.
	def jesterWheel(control, msg):
		pushSeqCmd(dt, f'JESTER_WHEEL.{control}', 1)
		pushSeqCmd(dt, f'JESTER_WHEEL.{control}', 0)
		pushSeqCmd(1, '', '', msg)
	pushSeqCmd(dt, 'scriptSpeech', 'Jester, take over countermeasures.')
	jesterWheel('PILOT_JESTER_UI_ACTION', 'Open the Jester wheel (A)')
	jesterWheel('PILOT_JESTER_OPTION_NAV_HOME', 'Wheel to the main menu, wherever it was left')
	jesterWheel('PILOT_JESTER_OPTION_6', 'Crew Contract')
	jesterWheel('PILOT_JESTER_OPTION_4', 'Countermeasures Dispensing')
	jesterWheel('PILOT_JESTER_OPTION_RIGHT', 'Manual > Jester (E)')
	# Selecting closes the wheel by itself (confirmed in-sim).  Don't hold A afterwards: on a closed wheel that opens it again.
	jesterWheel('PILOT_JESTER_OPTION_CENTER', 'Select Jester (W)')


# Fork addition: combat setup shared by both cold starts, run once the INS is aligned and Jester is present (his commands need him).
def pushCombatSetup(pushSeqCmd, dt):
	# Weapon Selector knob ... BOMBS.  The knob's index order isn't the manual's list order (index 2 is TV); 7 = BOMBS was confirmed in-sim.
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_SelectWeapon', 7)
	# Selective Jettison knob ... STORES (the down detent).  4 = STORES was confirmed in-sim.  Only pre-selects; PUSH TO JETT is never pressed.
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_Jettison_Selection_Knob', 4)

	if modernAvionicsRadar():
		# Modern Avionics mod: the same WSO settings, sent to the mod's own devices as absolute knob values.
		pushSeqCmd(0, '', '', 'F-4E Modern Avionics mod found: using its radar and RWR controls.')
		pushSeqCmd(dt, 'MODERN_F4E.SCREEN_BRIGHTNESS', 1.0) # Change Screen Brightness ... 10
		pushSeqCmd(dt, 'MODERN_F4E.SCREEN_CONTRAST', 1.0) # Change Screen Contrast ... 10
		pushSeqCmd(dt, 'MODERN_F4E.RANGE_CURSOR_BRIGHTNESS', 1.0) # Change Range-Cursor Brightness ... 10
		pushSeqCmd(dt, 'MODERN_F4E.OFFSET_CURSOR_BRIGHTNESS', 1.0) # Change Offset-Cursor Brightness ... 10
		pushSeqCmd(dt, 'MODERN_F4E.RADAR_POWER', 1.0) # Radar Power Controls ... all the way up (user, 2026-12-14: the mod needs it there).  0 = OFF, 0.25 = TEST, 0.5 = STBY, 0.75 = OPR, 1 = EMER
		pushSeqCmd(dt, 'MODERN_F4E.SCREEN_MODE', 0.8) # Select Screen Mode ... RDR (0.2 per position: OFF, STBY, DSCG TEST, RDR BIT, RDR, TV)
		# Select Radar Mode ... RDR.  The mod doesn't use this knob, but the stock command still turns it.
		pushSeqCmd(dt, 'RADAR.RADAR_Mode_Knob_RIO', 1)
		# Front seat: RWR screen brightness ... maximum.  The Interlock switch is left alone: the mod holds it in its own position and blocks inputs to it.
		pushSeqCmd(dt, 'MODERN_F4E.RWR_SCREEN_BRIGHTNESS', 1.0)
	else:
		# WSO radar screen: "Change Screen Brightness" ... maximum (it is at minimum in a cold aircraft).  Sent as int16 like the cockpit light knobs: full scale either way the app reads it.
		pushSeqCmd(dt, 'RADAR.RADAR_SCREEN_BRTNESS', int16(1))
		# The other three knobs around the WSO screen ... 10 (fully right), as the user sets them from the back seat (2026-12-09): contrast, range-cursor brightness, offset-cursor brightness.
		pushSeqCmd(dt, 'RADAR.RADAR_SCREEN_CONTRAST', int16(1))
		pushSeqCmd(dt, 'RADAR.RADAR_SCREEN_RNG', int16(1))
		pushSeqCmd(dt, 'RADAR.RADAR_SCREEN_OFS', int16(1))
		# WSO radar ... powered on, and its screen mode ... RDR.  Cold Start No Jester has already done both by now; here so the Jester cold start is sure to end the same way.
		pushSeqCmd(dt, 'RADAR.RADAR_Power_Knob_RIO', 3) # 0 = OFF, 1 = TEST, 2 = STBY, 3 = OPR, 4 = EMER
		pushSeqCmd(dt, 'RADAR.RADAR_SCREEN_MODE', 4) # 0 = OFF, 1 = STBY, 2 = DSCG TEST, 3 = RDR BIT, 4 = RDR, 5 = TV
		# WSO radar MODE knob ... RDR.  Index 1 is from the panel's order (BST, RDR, MAP, AIR-GRD, BEACON, TV; a cold aircraft has it at 0).
		pushSeqCmd(dt, 'RADAR.RADAR_Mode_Knob_RIO', 1)
		# Front seat: RWR screen brightness ... maximum, and the weapons Interlock switch ... IN (up).  The module's own binding lists the switch as Out, In, and a cold aircraft has it at 0 (OUT).
		pushSeqCmd(dt, 'RWR_INTERFACE.PILOT_RWR_KNOB', int16(1))
		pushSeqCmd(dt, 'WEAPONS.WEAPONS_Interlock_Switch', 1) # 0 = OUT, 1 = IN

	# Gun rate ... LOW (user, 2026-12-09).  The module's binding lists the switch as High, Low, and a cold aircraft has it at 0 (HIGH).
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_Gun_Rate', 1) # 0 = HIGH, 1 = LOW

	# Jester: radar active, 25 NM wide scan, jammer transmitting, chaff and flares single.  Pressed like the alignment command (1, then 0 to reset); 1 s apart so he acknowledges each.
	pushSeqCmd(dt, 'scriptSpeech', 'Setting up Jester for combat.')
	for jesterCommand in ['RADAR_OPERATION_ACTIVE', 'RADAR_RANGE_25_WIDE', 'SYSTEMS_JAMMER_TRANSMIT', 'SYSTEMS_CHAFF_MODE_SINGLE', 'SYSTEMS_FLARE_MODE_SINGLE']:
		pushSeqCmd(1, f'JESTER_WHEEL.JESTER_COMMAND_{jesterCommand}', 1)
		pushSeqCmd(dt, f'JESTER_WHEEL.JESTER_COMMAND_{jesterCommand}', 0)

	pushJesterCountermeasures(pushSeqCmd, dt)

	# Sight reticle depression ... 40 mils.  Calibrated in-sim: the knob is linear at about 245 mils full scale, so 40 / 245 = 0.164.
	pushSeqCmd(dt, 'HUD_AN_ASG_26.HUD_AdjustReticle', 0.164)

	# Formation lights ... ON, full brightness.  The mode switch is 3-position (0 = down, spring-loaded; 0.5 = middle; 1.0 = up); position 2 sends 1.0 (up), the same click DCS BIOS sent.
	pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_RIGHT_WALL_FORMATION_LIGHTS_MODE_SWITCH', 2)
	pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_RIGHT_WALL_FORMATION_LIGHTS_BRIGHTNESS_KNOB', 1)

# Fork addition: the Exterior Lights panel as the user set it (read from their cockpit, 2026-12-06): wing lights bright, fuselage and tail lights off, flasher switch at its cold position.
# The same by day and by night, at the end of both cold starts and the hot start; it overrides the mode switch position those scripts set at their start.
def pushExteriorLights(pushSeqCmd, dt):
	pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_FUSELAGE_SWITCH', 1) # 0 = DIM, 1 = OFF, 2 = BRT
	pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_TAIL_SWITCH', 1) # 0 = DIM, 1 = OFF, 2 = BRT
	pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_WING_SWITCH', 2) # 0 = DIM, 1 = OFF, 2 = BRT
	# Formation lights ... ON, full brightness, by day and by night (user, 2026-12-11).  Here so the hot start gets it too; the cold starts' combat setup sends the same two commands earlier.
	pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_RIGHT_WALL_FORMATION_LIGHTS_MODE_SWITCH', 2) # 0 = down (spring-loaded), 1 = middle, 2 = up (ON)
	pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_RIGHT_WALL_FORMATION_LIGHTS_BRIGHTNESS_KNOB', 1)
	pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_MODE_SWITCH', 0) # Read as 0 in the user's cockpit and in a cold aircraft.  The original script's note has 0 = STEADY, 1 = OFF, 2 = FLASH.


# Fork addition: RWR on, LOW ALT mode on, audio volume at maximum.  The last step of the cold starts and the hot start.  A generator: use yield from.
# The power and LOW ALT buttons are toggles, so each is pressed only if its lamp is off (the RWR keeps its LOW ALT state across a shutdown).
# cold says what to assume when a lamp can't be read: everything off after a cold start; otherwise the RWR already on and LOW ALT left alone.
def pushRwrSetup(pushSeqCmd, helper, dt, cold):
	def press(control):
		pushSeqCmd(dt, control, 1)
		pushSeqCmd(dt, control, 0)

	def lit(*lamps):
		values = [readArg(helper, lamp) for lamp in lamps]
		if all(value is None for value in values):
			return None
		return any(value is not None and value > 0 for value in values)

	yield # Run everything queued so far, then look at the RWR power lamp.
	powered = lit('PILOT_LIGHT_APR36_POWER', 'PILOT_LIGHT_APR36_PWR')
	if powered is None:
		powered = not cold
	if not powered:
		press('RWR_INTERFACE.PILOT_RWR_SYSTEM_POWER') # RWR System Power ... ON
		pushSeqCmd(12, '', '', 'Wait for the RWR self test (its lights flash for 9 seconds).')
		yield

	lowAlt = lit('PILOT_LIGHT_APR36_AAA_DEF')
	if lowAlt is None and not cold:
		pushSeqCmd(0, '', '', "Couldn't read the RWR LOW ALT lamp, so that mode was left as it is.")
	elif not lowAlt:
		press('RWR_INTERFACE.PILOT_RWR_AAA_DEFEAT') # LOW ALT mode ... ON

	# RWR Audio Volume ... maximum, after cold starts and the hot start alike (user, 2026-12-11).
	if modernAvionicsRadar():
		pushSeqCmd(dt, 'MODERN_F4E.RWR_AUDIO_VOLUME', 1.0) # The mod's RWR takes the volume as 0..1
	else:
		pushSeqCmd(dt, 'RWR_INTERFACE.PILOT_APR_AUDIO_KNOB', int16(1))

	# RWR System Test, a quick press so the test tones can be heard at the new volume (user, 2026-12-11: no need to hold it).
	pushSeqCmd(dt, 'RWR_INTERFACE.PILOT_RWR_LORO', 1) # System Test ... press
	pushSeqCmd(dt, 'RWR_INTERFACE.PILOT_RWR_LORO', 0) # ... release


# Brings a generator on line that stayed off after the engine start (fork addition): with both engines at idle, a generator whose GEN OUT light is still on gets its switch cycled OFF then GEN.
# Seen by the user after cartridge starts (2026-12-03): RH GEN OUT lit with everything else started correctly.  A generator switch that is at GEN before its engine runs does not always pick up.
# Done with the other generator on line, so the aircraft keeps its power while one switch is at OFF.  A generator (use yield from).
def pushGeneratorReset(pushSeqCmd, helper, dt):
	pushSeqCmd(3, '', '', 'Wait for the generators to come on line.')
	yield # Run everything queued so far, then look at the GEN OUT lights.
	for side, lamp, switch in (('Right', 'PILOT_LIGHT_RH_GEN_OUT', 'ELECTRICS.PILOT_R_GEN_SWITCH'), ('Left', 'PILOT_LIGHT_LH_GEN_OUT', 'ELECTRICS.PILOT_L_GEN_SWITCH')):
		value = readArg(helper, lamp)
		if value is not None and value > 0.5:
			pushSeqCmd(dt, switch, 1, f'{side} generator out: generator switch ... OFF') # 0 = EXTERNAL, 1 = OFF, 2 = GEN
			pushSeqCmd(1, switch, 2, f'{side} generator switch ... GEN')
			pushSeqCmd(2, '', '', f'Wait for the {side.lower()} generator.')
			yield # so the other generator is looked at with this one back on line


def Test(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3

	pushSeqCmd = helper.makePushSeqCmd(seq)

	# Test code here...

	# Put on helmet.
	pushSeqCmd(dt, 'COCKPITMECHANICS.HIDE_HELMET_PILOT', 0) # 0 = Helmet On, 1 = Helmet Off
	pushSeqCmd(14, '', '', 'Wait for boarding ladder to be removed.')

	if vars.get('time') == 'day':
		# Interior lights
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_RIGHT_WALL_INSTRUMENT_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # Also controls WSO panel.  0 = DIM, 1 = OFF, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		# Radar screen night filter
		pushSeqCmd(dt, 'RADAR.PILOT_DSCG_NIGHT_FILTER', 0) # 0 = Off, 1 = On
		# Exterior lights
		pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_MODE_SWITCH', 1) # 0 = STEADY, 1 = OFF, 2 = FLASH
	else:
		# Interior lights
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_RIGHT_WALL_INSTRUMENT_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # Also controls WSO panel.  0 = DIM, 1 = OFF, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		# Radar screen night filter
		pushSeqCmd(dt, 'RADAR.PILOT_DSCG_NIGHT_FILTER', 1) # 0 = Off, 1 = On
		# Exterior lights
		pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_MODE_SWITCH', 1) # 0 = STEADY, 1 = OFF, 2 = FLASH

	# Radios
	pushSeqCmd(dt, 'ARC164.UHF_Mode_Selector_Knob', 1) # 0 = OFF, 1 = T/R, 2 = T/R+G, 3 = ADF+G, 4 = ADF, 5 = GUARD
	pushSeqCmd(dt, 'ARC164.RIO_UHF_Mode_Selector_Knob', 1) # 0 = OFF, 1 = T/R, 2 = T/R+G, 3 = ADF+G, 4 = ADF, 5 = GUARD

	# Engine Master Switches ... ON
	# Turning on master switches before loading cartridges makes the crew chief respond by voice.  If switches aren't on, cartridges will be installed, but crew chief won't tell you.
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_LeftMasterSwitch', 1)
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_RightMasterSwitch', 1)
	pushSeqCmd(dt, 'scriptSpeech', 'Crew Chief, insert starter cartridges.', asyncFlag=False)
	pushSeqCmd(1, '', '', 'Wait for Jester/Crew Chief to be ready.')

	# Tell Crew Chief to insert starter cartridges.
	pushSeqCmd(dt, 'JESTER_WHEEL.CREW_CHIEF_COMMAND_AIR_SOURCE_LOAD_CARTRIDGES', 1)
	pushSeqCmd(dt, 'JESTER_WHEEL.CREW_CHIEF_COMMAND_AIR_SOURCE_LOAD_CARTRIDGES', 0) # Send 0 to reset the command after triggering it.
	pushSeqCmd(14, '', '', 'Wait for cartridges to be installed.')

	# Right Generator switch ... ON before firing the cartridge (fork addition; Chuck's Guide cartridge start, step 5).  Starts after a shutdown that left it OFF never lit; not confirmed in-sim that this was why.
	pushSeqCmd(dt, 'ELECTRICS.PILOT_R_GEN_SWITCH', 2) # 0 = EXTERNAL, 1 = OFF, 2 = GEN

	# Start right engine
	pushSeqCmd(dt, 'scriptSpeech', "Starting right engine.")
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_StartSwitch', 2) # 0 = LEFT, 1 = OFF, 2 = RIGHT
	# Release after 1 second.
	pushSeqCmd(1, 'ENGINECONTROLS.ENGINES_StartSwitch', 1) # 0 = LEFT, 1 = OFF, 2 = RIGHT
	# Wait to get past 10% RPM.
	pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_TACHOMETER_RIGHT_GAUGE', value=0.1, condition='>=', duration=0)
	# At 10% RPM, press and hold ignition button.
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_RightIgnition', 1)
	# Advance throttle to idle detent.
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_IdleStopRight_TOGGLE', 1)
	# Wait for engine to light off.
	pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_EXHAUST_TEMP_RIGHT_GAUGE', value=0.15, condition='>=', duration=0)
	#pushSeqCmd(5, '', '', 'Wait 5 seconds for engine to light off.')
	# Release ignition.
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_RightIgnition', 0)
	# Wait for RPM to reach idle (65%).
	pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_TACHOMETER_RIGHT_GAUGE', value=0.64, condition='>=', duration=3)
	# Right generator ... ON
	pushSeqCmd(dt, 'ELECTRICS.PILOT_R_GEN_SWITCH', 2) # 0 = EXTERNAL, 1 = OFF, 2 = GEN

	# Start left engine
	pushSeqCmd(dt, 'scriptSpeech', "Starting left engine.")
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_StartSwitch', 0) # 0 = LEFT, 1 = OFF, 2 = RIGHT
	# Release after 1 second.
	pushSeqCmd(1, 'ENGINECONTROLS.ENGINES_StartSwitch', 1) # 0 = LEFT, 1 = OFF, 2 = RIGHT
	# Wait to get past 10% RPM.
	pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_TACHOMETER_RIGHT_GAUGE', value=0.1, condition='>=', duration=0)
	# At 10% RPM, press and hold ignition button.
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_LeftIgnition', 1)
	# Advance throttle to idle detent.
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_IdleStopLeft_TOGGLE', 1)
	# Wait for engine to light off.
	pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_EXHAUST_TEMP_LEFT_GAUGE', value=0.15, condition='>=', duration=0)
	# Release ignition.
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_LeftIgnition', 0)
	# Wait for RPM to reach idle (65%).
	pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_TACHOMETER_LEFT_GAUGE', value=0.64, condition='>=', duration=3)
	# Right generator ... ON
	pushSeqCmd(dt, 'ELECTRICS.PILOT_L_GEN_SWITCH', 2) # 0 = EXTERNAL, 1 = OFF, 2 = GEN

	pushSeqCmd(dt, 'JESTER_WHEEL.JESTER_COMMAND_CREW_START_ALIGNMENT', 1)
	pushSeqCmd(dt, 'JESTER_WHEEL.JESTER_COMMAND_CREW_START_ALIGNMENT', 0)

	pushSeqCmd(dt, '', '', 'Wait for Jester prompt')
	pushSeqCmd(5, '', '', 'Prompt should be visible')
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_CENTER', 1) # Jester UI Middle/Select (W)
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_CENTER', 0)
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_2', 1)
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_2', 0)

	return seq


def JesterCommandTest(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3

	pushSeqCmd = helper.makePushSeqCmd(seq)

	"""
	The only one of these that seems to work is JESTER_WHEEL.JESTER_COMMAND_CREW_PRESENCE_DISABLED.  None of the others seem to do anything.
	"""
	#pushSeqCmd(dt, 'JESTER_WHEEL.JESTER_COMMAND_CREW_PRESENCE_DISABLED', 1)
	#pushSeqCmd(dt, 'JESTER_WHEEL.JESTER_COMMAND_CREW_PRESENCE_AUTO', 1)
	#pushSeqCmd(dt, 'F-4E/PLT_JESTER_COMMAND_RADAR_OPERATION_STANDBY ', 'TOGGLE')
	#pushSeqCmd(dt, 'F-4E/PLT_JESTER_COMMAND_RADAR_OPERATION_ACTIVE', 'TOGGLE')
	#pushSeqCmd(dt, 'F-4E/PLT_JESTER_COMMAND_RADAR_RANGE_25_NARROW', 'TOGGLE')

	"""
	The Jester wheel interface does work, but it's clunky and not idempotent.  When you open it, it may be in the base menu, a sub-menu, or in a selector.  Press LShift-1 to go up/back one level, but if you press it while at the base menu the wheel will close.  You can put the wheel into a known state by pressing "A, LShift-1, LShift-1, LShift-1", which will always close the wheel and leave it at the base menu, but that's time consuming.

	You can close the wheel by holding down A for 0.5 seconds (other times may work also, but probably can't be much shorter than that).  If the wheel is already closed, long-A will also open it.  To close the wheel idempotically, press LShift-1, which will close the wheel if it's open, but won't open it if it's closed.
	"""

	# This will open the wheel, return to the base menu, and close it.
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_UI_ACTION', 1) # Jester UI Action, opens the wheel (A)
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_UI_ACTION', 0)
	pushSeqCmd(1, '', '', 'wait')
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_BACK', 1) # Jester UI Back (LShift+1)
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_BACK', 0)
	pushSeqCmd(1, '', '', 'wait')
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_BACK', 1) # Jester UI Back (LShift+1)
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_BACK', 0)
	pushSeqCmd(1, '', '', 'wait')
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_BACK', 1) # Jester UI Back (LShift+1)
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_BACK', 0)

	## Enable Jester using the wheel interface.
	#pushSeqCmd(dt, 'scriptKeyboard', 'a')
	#pushSeqCmd(1, '', '', 'wait')
	## Jester
	#pushSeqCmd(dt, 'scriptKeyboard', 'LCtrl down')
	#pushSeqCmd(dt, 'scriptKeyboard', '6')
	#pushSeqCmd(dt, 'scriptKeyboard', 'LCtrl up')
	#pushSeqCmd(1, '', '', 'wait')
	## Presense
	#pushSeqCmd(dt, 'scriptKeyboard', 'LCtrl down')
	#pushSeqCmd(dt, 'scriptKeyboard', '1')
	#pushSeqCmd(dt, 'scriptKeyboard', 'LCtrl up')
	#pushSeqCmd(1, '', '', 'wait')
	## Auto
	#pushSeqCmd(dt, 'scriptKeyboard', 'w')

	## Jester radar active.
	#pushSeqCmd(dt, 'scriptKeyboard', 'a')
	#pushSeqCmd(1, '', '', 'wait')
	## Radar
	#pushSeqCmd(dt, 'scriptKeyboard', 'LCtrl down')
	#pushSeqCmd(dt, 'scriptKeyboard', '2')
	#pushSeqCmd(dt, 'scriptKeyboard', 'LCtrl up')
	#pushSeqCmd(1, '', '', 'wait')
	## Operation
	#pushSeqCmd(dt, 'scriptKeyboard', 'LCtrl down')
	#pushSeqCmd(dt, 'scriptKeyboard', '1')
	#pushSeqCmd(dt, 'scriptKeyboard', 'LCtrl up')
	#pushSeqCmd(1, '', '', 'wait')
	## Active
	#pushSeqCmd(dt, 'scriptKeyboard', 'w')

	# Jester radar 25nm narrow.
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_UI_ACTION', 1) # Jester UI Action, opens the wheel (A)
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_UI_ACTION', 0)
	pushSeqCmd(1, '', '', 'wait')
	# Radar
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_2', 1) # Jester UI Option 2 (LCtrl+2)
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_2', 0)
	pushSeqCmd(1, '', '', 'wait')
	# ScanType
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_5', 1) # Jester UI Option 5 (LCtrl+5)
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_5', 0)
	pushSeqCmd(1, '', '', 'wait')
	# 25 nm narrow
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_RIGHT', 1) # Jester UI Right (E)
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_RIGHT', 0)
	pushSeqCmd(1, '', '', 'wait')
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_CENTER', 1) # Jester UI Middle/Select (W)
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_CENTER', 0)

	return seq


def ColdStartWithJester(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.2

	pushSeqCmd = helper.makePushSeqCmd(seq)

	pushSeqCmd(0, '', '', "Running Cold Start sequence")

	# Put on helmet.
	pushSeqCmd(dt, 'COCKPITMECHANICS.HIDE_HELMET_PILOT', 0) # 0 = Helmet On, 1 = Helmet Off
	pushSeqCmd(14, '', '', 'Wait for boarding ladder to be removed.')

	if vars.get('time') == 'day':
		# Interior lights
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_RIGHT_WALL_INSTRUMENT_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # Also controls WSO panel.  0 = DIM, 1 = OFF, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		# Radar screen night filter
		pushSeqCmd(dt, 'RADAR.PILOT_DSCG_NIGHT_FILTER', 0) # 0 = Off, 1 = On
		# Exterior lights
		pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_MODE_SWITCH', 1) # 0 = STEADY, 1 = OFF, 2 = FLASH
	else:
		# Interior lights
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_RIGHT_WALL_INSTRUMENT_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # Also controls WSO panel.  0 = DIM, 1 = OFF, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		# Radar screen night filter
		pushSeqCmd(dt, 'RADAR.PILOT_DSCG_NIGHT_FILTER', 1) # 0 = Off, 1 = On
		# Exterior lights
		pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_MODE_SWITCH', 1) # 0 = STEADY, 1 = OFF, 2 = FLASH

	# Radios
	pushSeqCmd(dt, 'ARC164.UHF_Mode_Selector_Knob', 1) # 0 = OFF, 1 = T/R, 2 = T/R+G, 3 = ADF+G, 4 = ADF, 5 = GUARD
	pushSeqCmd(dt, 'ARC164.RIO_UHF_Mode_Selector_Knob', 1) # 0 = OFF, 1 = T/R, 2 = T/R+G, 3 = ADF+G, 4 = ADF, 5 = GUARD

	# Engine Master Switches ... ON
	# Turning on master switches before loading cartridges makes the crew chief respond by voice.  If switches aren't on, cartridges will be installed, but crew chief won't tell you.
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_LeftMasterSwitch', 1)
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_RightMasterSwitch', 1)
	pushSeqCmd(dt, 'scriptSpeech', 'Crew Chief, insert starter cartridges.')
	pushSeqCmd(2, '', '', 'Wait for Crew Chief to be ready.')

	# Tell Crew Chief to insert starter cartridges.
	pushSeqCmd(dt, 'JESTER_WHEEL.CREW_CHIEF_COMMAND_AIR_SOURCE_LOAD_CARTRIDGES', 1)
	pushSeqCmd(dt, 'JESTER_WHEEL.CREW_CHIEF_COMMAND_AIR_SOURCE_LOAD_CARTRIDGES', 0) # Send 0 to reset the command after triggering it.
	pushSeqCmd(14, '', '', 'Wait for cartridges to be installed.')

	# Right Generator switch ... ON before firing the cartridge (fork addition; Chuck's Guide cartridge start, step 5).  Starts after a shutdown that left it OFF never lit; not confirmed in-sim that this was why.
	pushSeqCmd(dt, 'ELECTRICS.PILOT_R_GEN_SWITCH', 2) # 0 = EXTERNAL, 1 = OFF, 2 = GEN

	# Start right engine
	pushSeqCmd(dt, 'scriptSpeech', "Starting right engine.")
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_StartSwitch', 2) # 0 = LEFT, 1 = OFF, 2 = RIGHT
	# Release after 1 second.
	pushSeqCmd(1, 'ENGINECONTROLS.ENGINES_StartSwitch', 1) # 0 = LEFT, 1 = OFF, 2 = RIGHT
	# Wait to get past 10% RPM.
	pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_TACHOMETER_RIGHT_GAUGE', value=0.1, condition='>=', duration=0)
	# At 10% RPM, press and hold ignition button.
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_RightIgnition', 1)
	# Advance throttle to idle detent.
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_IdleStopRight_TOGGLE', 1)
	# Wait for engine to light off.
	pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_EXHAUST_TEMP_RIGHT_GAUGE', value=0.15, condition='>=', duration=0)
	#pushSeqCmd(5, '', '', 'Wait 5 seconds for engine to light off.')
	# Release ignition.
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_RightIgnition', 0)
	# Wait for RPM to reach idle (65%).
	pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_TACHOMETER_RIGHT_GAUGE', value=0.64, condition='>=', duration=3)
	# Right generator ... ON
	pushSeqCmd(dt, 'ELECTRICS.PILOT_R_GEN_SWITCH', 2) # 0 = EXTERNAL, 1 = OFF, 2 = GEN

	# Start left engine
	pushSeqCmd(dt, 'scriptSpeech', "Starting left engine.")
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_StartSwitch', 0) # 0 = LEFT, 1 = OFF, 2 = RIGHT
	# Release after 1 second.
	pushSeqCmd(1, 'ENGINECONTROLS.ENGINES_StartSwitch', 1) # 0 = LEFT, 1 = OFF, 2 = RIGHT
	# Wait to get past 10% RPM.
	pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_TACHOMETER_RIGHT_GAUGE', value=0.1, condition='>=', duration=0)
	# At 10% RPM, press and hold ignition button.
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_LeftIgnition', 1)
	# Advance throttle to idle detent.
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_IdleStopLeft_TOGGLE', 1)
	# Wait for engine to light off.
	pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_EXHAUST_TEMP_LEFT_GAUGE', value=0.15, condition='>=', duration=0)
	# Release ignition.
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_LeftIgnition', 0)
	# Wait for RPM to reach idle (65%).
	pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_TACHOMETER_LEFT_GAUGE', value=0.64, condition='>=', duration=3)
	# Right generator ... ON
	pushSeqCmd(dt, 'ELECTRICS.PILOT_L_GEN_SWITCH', 2) # 0 = EXTERNAL, 1 = OFF, 2 = GEN

	yield from pushGeneratorReset(pushSeqCmd, helper, dt)

	# Prompt Jester to start alignment as soon as the generator is on.
	pushSeqCmd(dt, 'JESTER_WHEEL.JESTER_COMMAND_CREW_START_ALIGNMENT', 1)
	pushSeqCmd(dt, 'JESTER_WHEEL.JESTER_COMMAND_CREW_START_ALIGNMENT', 0)
	pushSeqCmd(dt, '', '', 'Wait for Jester prompt')
	pushSeqCmd(5, '', '', 'Prompt should be visible')
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_CENTER', 1) # Jester UI Middle/Select (W)
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_CENTER', 0)
	# Option 1 for Full alignment.  Option 2 for BATH alignment.
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_2', 1)
	pushSeqCmd(dt, 'JESTER_WHEEL.PILOT_JESTER_OPTION_2', 0)

	pushSeqCmd(dt, 'CANOPYCONTROLS.CANOPYCONTROLS_ActuatePilotCanopy', 0) # 0 = Close, 1 = Open

	# Radar altimeter ... ON, but leave bug at 0 ft
	pushSeqCmd(dt, 'RADARALTIMETER.RADAR_ALTIMETER_LowAltSet', 0.1)

	# DSCG screen mode switch
	pushSeqCmd(dt, 'RADAR.PILOT_DSCG_MODE', 0) # 0 = RADAR, 1 = OFF, 2 = TV

	# IFF
	pushSeqCmd(dt, 'IFF.PILOT_IFF_MASTER_Knob', 3) # 0 = OFF, 1 = STBY, 2 = LOW, 3 = NOR, 4 = EMER

	# Antiskid
	pushSeqCmd(dt, 'GEARANDHOOK.LANDING_GEAR_AntiSkid', 1)

	# Backup ADI
	pushSeqCmd(dt, 'EMERGENCYATTITUDEINDICATOR.EMERG_ADI_Cage', 0)

	# Sight mode
	pushSeqCmd(dt, 'HUD_AN_ASG_26.HUD_SelectHUDMode', 2) # 0 = OFF, 1 = STBY, 2 = CAGE, 3 = A/G, 4 = A/A, 5 = BIT 1, 6 = BIT 2

	# ADI flight director switch
	pushSeqCmd(dt, 'FLIGHTDIRECTORCOMPUTER.NAV_FUNCT_SEL_PANEL_FD_KNOB', 1)

	# Wait for alignment to complete.  With Jester, that's when he moves the INS Power knob to NAV.
	pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/INS_AN_ASN_63.INS_WSO_POWER_KNOB', value=3, condition='=', duration=0)
	pushSeqCmd(dt, '', '', 'Wait for Jester to finish talking.')
	pushSeqCmd(7, '', '', 'Finished')
	pushSeqCmd(dt, 'scriptSpeech', "Alignment complete.")

	# Combat setup once the INS is aligned (fork addition).
	pushCombatSetup(pushSeqCmd, dt)

	# Reference System switch ... PRIM
	pushSeqCmd(dt, 'ADI_ARU_11_A.MAINADI_reference_absolute', 0) # 0 = PRIM, 1 = STBY
	pushSeqCmd(5, '', '', 'Wait for compass.')

	# Compass Sync knob ... SYNC for a few seconds, then release back to SLAVED
	pushSeqCmd(dt, 'COMPASSSYSTEM.PILOT_COMPASS_PILOT_MODE_SELECTOR_KNOB', 3) # 0 = COMP, 1 = DC, 2 = SLAVED, 3 = SYNC
	pushSeqCmd(4, 'COMPASSSYSTEM.PILOT_COMPASS_PILOT_MODE_SELECTOR_KNOB', 2) # 0 = COMP, 1 = DC, 2 = SLAVED, 3 = SYNC

	# CADC correction
	pushSeqCmd(dt, 'CADC.SPC_switch', 2) # 0 = OFF, 1 = NORM, 2 = RESET
	pushSeqCmd(4, 'CADC.SPC_switch', 1) # 0 = OFF, 1 = NORM, 2 = RESET

	# Altimeter (only do this after CADC correction?)
	pushSeqCmd(dt, 'BAROMETRICALTIMETER.ALTIMETER_Mode', 2)
	# No need to move the lever back after setting it, just wait 3 seconds.
	pushSeqCmd(3, '', '', 'Wait for STBY flag to disappear.')

	# Countermeasures
	pushSeqCmd(dt, 'COUNTERMEASURES.CHAFF_MODE', 1) # 0 = OFF, 1 = SGL, 2 = MULT, 3 = PROG
	pushSeqCmd(dt, 'COUNTERMEASURES.FLARE_MODE', 1) # 0 = OFF, 1 = SGL, 2 = PROG

	# Stab Aug
	pushSeqCmd(dt, 'INPUTCONTROLS.AFCS_ENGAGE_STAB_AUG_PITCH', 1)
	pushSeqCmd(dt, 'INPUTCONTROLS.AFCS_ENGAGE_STAB_AUG_ROLL', 1)
	pushSeqCmd(dt, 'INPUTCONTROLS.AFCS_ENGAGE_STAB_AUG_YAW', 1)

	# Oxygen
	pushSeqCmd(dt, 'OXYGENSYSTEM.OXYGENSYSTEM_Pilot_Set_Ox_Ratio', 0) # 0 = NORMAL OXYGEN, 1 = 100% OXYGEN
	pushSeqCmd(dt, 'OXYGENSYSTEM.OXYGENSYSTEM_Pilot_Set_Ox_Supply', 0) # 0 = ON, 1 = OFF
	pushSeqCmd(dt, 'OXYGENSYSTEM.OXYGENSYSTEM_RIO_Set_Ox_Ratio', 0) # 0 = NORMAL OXYGEN, 1 = 100% OXYGEN
	pushSeqCmd(dt, 'OXYGENSYSTEM.OXYGENSYSTEM_RIO_Set_Ox_Supply', 0) # 0 = ON, 1 = OFF

	# RDR MSL CW switch ... CW ON
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_CW_Switch', 2) # 0 = OFF, 1 = STBY, 2 = CW ON

	# Fuze switch
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_Arm_Switch', 2) # 0 = SAFE, 1 = NOSE, 2 = NOSE & TAIL, 3 = TAIL

	# Bomb quantity
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_SelectBombQty', 11) # 0 = P, 1 = S, 2 = C, 3 = 18, 4 = 12, 5 = 9, 6 = 6, 7 = 5, 8 = 4, 9 = 3, 10 = 2, 11 = 1

	# Arm gun
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_Gun_Arm', 1)

	# Master Arm
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_Master_Arm',  1)

	# Jester, radar to active.
	#pushSeqCmd(dt, 'F-4E/PLT_JESTER_COMMAND_RADAR_OPERATION_ACTIVE', 'TOGGLE') # FIXME This doesn't work.

	# Jester, radar auto-focus on.
	#pushSeqCmd(dt, 'F-4E/PLT_JESTER_COMMAND_RADAR_AUTO_FOCUS_ON', 'TOGGLE') # FIXME This doesn't work.

	pushModernAvionicsHud(pushSeqCmd, dt)
	pushExteriorLights(pushSeqCmd, dt)
	yield from pushRwrSetup(pushSeqCmd, helper, dt, cold=True)

	pushSeqCmd(dt, 'scriptSpeech', "Manual steps remaining: Lights, Radios.  If carrying drop tanks set External Tanks Feed switch.  Set takeoff trim, 2 units nose down.  Set up Jester as needed.")

	return seq


def ColdStartNoJester(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.2

	pushSeqCmd = helper.makePushSeqCmd(seq)

	def pushJesterCmd(dt, command):
		pushSeqCmd(dt, command, 1)
		pushSeqCmd(dt, command, 0)

	pushSeqCmd(0, '', '', "Running Cold Start sequence")

	# Put on helmet.
	pushSeqCmd(dt, 'COCKPITMECHANICS.HIDE_HELMET_PILOT', 0) # 0 = Helmet On, 1 = Helmet Off
	pushSeqCmd(14, '', '', 'Wait for boarding ladder to be removed.')

	# Disable Jester.
	pushSeqCmd(dt, 'scriptSpeech', 'Disabling Jester for the start sequence.')
	pushJesterCmd(dt, 'JESTER_WHEEL.JESTER_COMMAND_CREW_PRESENCE_DISABLED')

	if vars.get('time') == 'day':
		# Interior lights
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_RIGHT_WALL_INSTRUMENT_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # Also controls WSO panel.  0 = DIM, 1 = OFF, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		# Radar screen night filter
		pushSeqCmd(dt, 'RADAR.PILOT_DSCG_NIGHT_FILTER', 0) # 0 = Off, 1 = On
		# Exterior lights
		pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_MODE_SWITCH', 1) # 0 = STEADY, 1 = OFF, 2 = FLASH
	else:
		# Interior lights
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_RIGHT_WALL_INSTRUMENT_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # Also controls WSO panel.  0 = DIM, 1 = OFF, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		# Radar screen night filter
		pushSeqCmd(dt, 'RADAR.PILOT_DSCG_NIGHT_FILTER', 1) # 0 = Off, 1 = On
		# Exterior lights
		pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_MODE_SWITCH', 1) # 0 = STEADY, 1 = OFF, 2 = FLASH

	# Radios
	pushSeqCmd(dt, 'ARC164.UHF_Mode_Selector_Knob', 1) # 0 = OFF, 1 = T/R, 2 = T/R+G, 3 = ADF+G, 4 = ADF, 5 = GUARD
	pushSeqCmd(dt, 'ARC164.RIO_UHF_Mode_Selector_Knob', 1) # 0 = OFF, 1 = T/R, 2 = T/R+G, 3 = ADF+G, 4 = ADF, 5 = GUARD

	# Engine Master Switches ... ON
	# Turning on master switches before loading cartridges makes the crew chief respond by voice.  If switches aren't on, cartridges will be installed, but crew chief won't tell you.
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_LeftMasterSwitch', 1)
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_RightMasterSwitch', 1)
	pushSeqCmd(2, '', '', 'Wait for Crew Chief to be ready.')

	if vars.get('engineStart') == 'cartridge':
		# Tell Crew Chief to insert starter cartridges.
		pushSeqCmd(dt, 'scriptSpeech', 'Crew Chief, insert starter cartridges.')
		pushJesterCmd(dt, 'JESTER_WHEEL.CREW_CHIEF_COMMAND_AIR_SOURCE_LOAD_CARTRIDGES')
		pushSeqCmd(14, '', '', 'Wait for cartridges to be installed.')

		# Right Generator switch ... ON before firing the cartridge (fork addition; Chuck's Guide cartridge start, step 5).  Starts after a shutdown that left it OFF never lit; not confirmed in-sim that this was why.
		pushSeqCmd(dt, 'ELECTRICS.PILOT_R_GEN_SWITCH', 2) # 0 = EXTERNAL, 1 = OFF, 2 = GEN

		# Start right engine
		pushSeqCmd(dt, 'scriptSpeech', "Starting right engine.")
		pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_StartSwitch', 2) # 0 = LEFT, 1 = OFF, 2 = RIGHT
		# Release after 1 second.
		pushSeqCmd(1, 'ENGINECONTROLS.ENGINES_StartSwitch', 1) # 0 = LEFT, 1 = OFF, 2 = RIGHT
		# Wait to get past 10% RPM.
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_TACHOMETER_RIGHT_GAUGE', value=0.1, condition='>=', duration=0)
		# At 10% RPM, press and hold ignition button.
		pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_RightIgnition', 1)
		# Advance throttle to idle detent.
		pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_IdleStopRight_TOGGLE', 1)
		# Wait for engine to light off.
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_EXHAUST_TEMP_RIGHT_GAUGE', value=0.15, condition='>=', duration=0)
		#pushSeqCmd(5, '', '', 'Wait 5 seconds for engine to light off.')
		# Release ignition.
		pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_RightIgnition', 0)
		# Wait for RPM to reach idle (65%).
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_TACHOMETER_RIGHT_GAUGE', value=0.64, condition='>=', duration=3)
		# Right generator ... ON
		pushSeqCmd(dt, 'ELECTRICS.PILOT_R_GEN_SWITCH', 2) # 0 = EXTERNAL, 1 = OFF, 2 = GEN

		# Start left engine
		pushSeqCmd(dt, 'scriptSpeech', "Starting left engine.")
		pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_StartSwitch', 0) # 0 = LEFT, 1 = OFF, 2 = RIGHT
		# Release after 1 second.
		pushSeqCmd(1, 'ENGINECONTROLS.ENGINES_StartSwitch', 1) # 0 = LEFT, 1 = OFF, 2 = RIGHT
		# Wait to get past 10% RPM.
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_TACHOMETER_RIGHT_GAUGE', value=0.1, condition='>=', duration=0)
		# At 10% RPM, press and hold ignition button.
		pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_LeftIgnition', 1)
		# Advance throttle to idle detent.
		pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_IdleStopLeft_TOGGLE', 1)
		# Wait for engine to light off.
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_EXHAUST_TEMP_LEFT_GAUGE', value=0.15, condition='>=', duration=0)
		# Release ignition.
		pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_LeftIgnition', 0)
		# Wait for RPM to reach idle (65%).
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_TACHOMETER_LEFT_GAUGE', value=0.64, condition='>=', duration=3)
		# Right generator ... ON
		pushSeqCmd(dt, 'ELECTRICS.PILOT_L_GEN_SWITCH', 2) # 0 = EXTERNAL, 1 = OFF, 2 = GEN
	else:
		# Tell Crew Chief to attach external air to right engine.
		pushSeqCmd(dt, 'scriptSpeech', 'Crew Chief, connect ground air supply to right engine.', asyncFlag=False)
		pushJesterCmd(dt, 'JESTER_WHEEL.CREW_CHIEF_COMMAND_AIR_SOURCE_CONNECT_RIGHT')
		pushSeqCmd(14, '', '', 'Wait for external air to be connected.')

		pushSeqCmd(dt, 'scriptSpeech', 'Crew Chief, start ground air supply.', asyncFlag=False)
		pushJesterCmd(dt, 'JESTER_WHEEL.CREW_CHIEF_COMMAND_AIR_SOURCE_START')
		# Start right engine
		pushSeqCmd(dt, 'scriptSpeech', "Starting right engine.")
		# Wait to get past 10% RPM.
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_TACHOMETER_RIGHT_GAUGE', value=0.1, condition='>=', duration=0)
		# At 10% RPM, press and hold ignition button.
		pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_RightIgnition', 1)
		# Advance throttle to idle detent.
		pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_IdleStopRight_TOGGLE', 1)
		# Wait for engine to light off.
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_EXHAUST_TEMP_RIGHT_GAUGE', value=0.15, condition='>=', duration=0)
		#pushSeqCmd(5, '', '', 'Wait 5 seconds for engine to light off.')
		# Release ignition.
		pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_RightIgnition', 0)
		# Wait for RPM to reach 45% and turn off air.
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_TACHOMETER_RIGHT_GAUGE', value=0.45, condition='>=', duration=0)
		pushSeqCmd(dt, 'scriptSpeech', 'Crew Chief, stop ground air supply.', asyncFlag=False)
		pushJesterCmd(dt, 'JESTER_WHEEL.CREW_CHIEF_COMMAND_AIR_SOURCE_STOP')
		pushSeqCmd(5, '', '', 'Wait for external air to stop.')
		# Connect air to left engine.
		pushSeqCmd(dt, 'scriptSpeech', 'Crew Chief, connect ground air supply to left engine.', asyncFlag=False)
		pushJesterCmd(dt, 'JESTER_WHEEL.CREW_CHIEF_COMMAND_AIR_SOURCE_CONNECT_LEFT')
		pushSeqCmd(5, '', '', 'Wait for external air to be connected.')
		# Wait for RPM to reach idle (65%).
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_TACHOMETER_RIGHT_GAUGE', value=0.64, condition='>=', duration=3)
		# Right generator ... ON
		pushSeqCmd(dt, 'ELECTRICS.PILOT_R_GEN_SWITCH', 2) # 0 = EXTERNAL, 1 = OFF, 2 = GEN

		# Start left engine
		pushSeqCmd(dt, 'scriptSpeech', "Crew Chief, start ground air supply.", asyncFlag=False)
		pushJesterCmd(dt, 'JESTER_WHEEL.CREW_CHIEF_COMMAND_AIR_SOURCE_START')
		# Wait to get past 10% RPM.
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_TACHOMETER_LEFT_GAUGE', value=0.1, condition='>=', duration=0)
		# At 10% RPM, press and hold ignition button.
		pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_LeftIgnition', 1)
		# Advance throttle to idle detent.
		pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_IdleStopLeft_TOGGLE', 1)
		# Wait for engine to light off.
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_EXHAUST_TEMP_LEFT_GAUGE', value=0.15, condition='>=', duration=0)
		# Release ignition.
		pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_LeftIgnition', 0)
		# Wait for RPM to reach 45% and turn off air.
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_TACHOMETER_LEFT_GAUGE', value=0.45, condition='>=', duration=0)
		pushSeqCmd(dt, 'scriptSpeech', 'Crew Chief, stop ground air supply.', asyncFlag=False)
		pushJesterCmd(dt, 'JESTER_WHEEL.CREW_CHIEF_COMMAND_AIR_SOURCE_STOP')
		pushSeqCmd(5, '', '', 'Wait for external air to stop.')
		# Disconnect air supply.
		pushSeqCmd(dt, 'scriptSpeech', 'Crew Chief, disconnect ground air supply.', asyncFlag=False)
		pushJesterCmd(dt, 'JESTER_WHEEL.CREW_CHIEF_COMMAND_AIR_SOURCE_DISCONNECT')
		# Wait for RPM to reach idle (65%).
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.ENGINES_TACHOMETER_LEFT_GAUGE', value=0.64, condition='>=', duration=3)
		# Left generator ... ON
		pushSeqCmd(dt, 'ELECTRICS.PILOT_L_GEN_SWITCH', 2) # 0 = EXTERNAL, 1 = OFF, 2 = GEN

	yield from pushGeneratorReset(pushSeqCmd, helper, dt)

	# Navigation Computer Mode knob ... STBY
	pushSeqCmd(dt, 'NavigationComputer_AN_ASN_46A.RIO_NAV_COMP_FUNCTION_SELECTOR_KNOB', 1) # 0 = OFF, 1 = STBY, 2 = TGT1, 3 = TGT2, 4 = RESET

	# Begin alignment.
	if vars.get('alignment') == 'bath':
		# BATH alignment:
		pushSeqCmd(dt, 'scriptSpeech', "Starting BATH alignment.")
		# INS Power knob ... STBY
		pushSeqCmd(dt, 'INS_AN_ASN_63.INS_WSO_POWER_KNOB', 1) # 0 = OFF, 1 = STBY, 2 = ALIGN, 3 = NAV
		# After 1 second, INS Power knob ... ALIGN
		pushSeqCmd(1, 'INS_AN_ASN_63.INS_WSO_POWER_KNOB', 2) # 0 = OFF, 1 = STBY, 2 = ALIGN, 3 = NAV
	else:
		# Full alignment:
		pushSeqCmd(dt, 'scriptSpeech', "Starting full alignment.")
		# INS Power knob ... STBY
		pushSeqCmd(dt, 'INS_AN_ASN_63.INS_WSO_POWER_KNOB', 1) # 0 = OFF, 1 = STBY, 2 = ALIGN, 3 = NAV

	# Close pilot and WSO canopies.
	pushSeqCmd(dt, 'CANOPYCONTROLS.CANOPYCONTROLS_ActuatePilotCanopy', 0) # 0 = Close, 1 = Open
	pushSeqCmd(dt, 'CANOPYCONTROLS.CANOPYCONTROLS_ActuateCopilotCanopy', 0) # 0 = Close, 1 = Open

	# Turn on radar.
	pushSeqCmd(dt, 'RADAR.RADAR_Power_Knob_RIO', 3) # 0 = OFF, 1 = TEST, 2 = STBY, 3 = OPR, 4 = EMER
	# Turn on DSCG screen..
	pushSeqCmd(dt, 'RADAR.RADAR_SCREEN_MODE', 4) # 0 = OFF, 1 = STBY, 2 = DSCG TEST, 3 = RDR BIT, 4 = RDR, 5 = TV

	# Radar altimeter ... ON, but leave bug at 0 ft
	pushSeqCmd(dt, 'RADARALTIMETER.RADAR_ALTIMETER_LowAltSet', 0.1)

	# DSCG screen mode switch
	pushSeqCmd(dt, 'RADAR.PILOT_DSCG_MODE', 0) # 0 = RADAR, 1 = OFF, 2 = TV

	# IFF
	pushSeqCmd(dt, 'IFF.PILOT_IFF_MASTER_Knob', 3) # 0 = OFF, 1 = STBY, 2 = LOW, 3 = NOR, 4 = EMER

	# Antiskid
	pushSeqCmd(dt, 'GEARANDHOOK.LANDING_GEAR_AntiSkid', 1)

	# Backup ADI
	pushSeqCmd(dt, 'EMERGENCYATTITUDEINDICATOR.EMERG_ADI_Cage', 0)

	# Sight mode
	pushSeqCmd(dt, 'HUD_AN_ASG_26.HUD_SelectHUDMode', 2) # 0 = OFF, 1 = STBY, 2 = CAGE, 3 = A/G, 4 = A/A, 5 = BIT 1, 6 = BIT 2

	# ADI flight director switch
	pushSeqCmd(dt, 'FLIGHTDIRECTORCOMPUTER.NAV_FUNCT_SEL_PANEL_FD_KNOB', 1)

	# Wait for alignment to complete.
	if vars.get('alignment') == 'bath':
		# Wait for the ALIGN light to come on.  If the light is completely dimmed, it will never be detected.  Takes ~2.5 to 3+ mins.
		# Fork change: duration 0 instead of the original 2 seconds.  Recorded in-sim, the light FLASHES about once a second when BATH is ready (on at 138 s after ALIGN), so it is never lit for 2 seconds in a row and the original wait never ended.
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.INS_WSO_ALIGN_LIGHT', value=0, condition='>', duration=0)
		pushSeqCmd(dt, 'INS_AN_ASN_63.INS_WSO_POWER_KNOB', 3) # 0 = OFF, 1 = STBY, 2 = ALIGN, 3 = NAV
	else:
		# The HEAT light should come on almost immediately.  Wait for HEAT light to go out, ~5-6 mins.
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.INS_WSO_HEAT_LIGHT', value=0, condition='=', duration=2)
		# After the system is warmed up, INS Power knob ... ALIGN
		pushSeqCmd(1, 'INS_AN_ASN_63.INS_WSO_POWER_KNOB', 2) # 0 = OFF, 1 = STBY, 2 = ALIGN, 3 = NAV
		# Wait for ALIGN light to be lit for 2 seconds.  This means the BATH alignment is complete.  Takes ~3 mins.
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.INS_WSO_ALIGN_LIGHT', value=0, condition='>', duration=2)
		# Wait for ALIGN ilght to start flashing.  This means the full alignment is complete.  Takes ~3m45s.
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.INS_WSO_ALIGN_LIGHT', value=0, condition='=', duration=0)
		pushSeqCmd(dt, 'scriptCockpitState', control='F-4E-45MC/arg.INS_WSO_ALIGN_LIGHT', value=0, condition='>', duration=0)
		pushSeqCmd(dt, 'INS_AN_ASN_63.INS_WSO_POWER_KNOB', 3) # 0 = OFF, 1 = STBY, 2 = ALIGN, 3 = NAV
	pushSeqCmd(dt, 'scriptSpeech', "Alignment complete.")

	# Reference System switch ... PRIM
	pushSeqCmd(dt, 'ADI_ARU_11_A.MAINADI_reference_absolute', 0) # 0 = PRIM, 1 = STBY
	pushSeqCmd(5, '', '', 'Wait for compass.')

	# Compass Sync knob ... SYNC for a few seconds, then release back to SLAVED
	pushSeqCmd(dt, 'COMPASSSYSTEM.PILOT_COMPASS_PILOT_MODE_SELECTOR_KNOB', 3) # 0 = COMP, 1 = DC, 2 = SLAVED, 3 = SYNC
	pushSeqCmd(4, 'COMPASSSYSTEM.PILOT_COMPASS_PILOT_MODE_SELECTOR_KNOB', 2) # 0 = COMP, 1 = DC, 2 = SLAVED, 3 = SYNC

	# CADC correction
	pushSeqCmd(dt, 'CADC.SPC_switch', 2) # 0 = OFF, 1 = NORM, 2 = RESET
	pushSeqCmd(4, 'CADC.SPC_switch', 1) # 0 = OFF, 1 = NORM, 2 = RESET

	# Altimeter (only do this after CADC correction?)
	pushSeqCmd(dt, 'BAROMETRICALTIMETER.ALTIMETER_Mode', 2)
	# No need to move the lever back after setting it, just wait 3 seconds.
	pushSeqCmd(3, '', '', 'Wait for STBY flag to disappear.')

	# Countermeasures
	pushSeqCmd(dt, 'COUNTERMEASURES.CHAFF_MODE', 1) # 0 = OFF, 1 = SGL, 2 = MULT, 3 = PROG
	pushSeqCmd(dt, 'COUNTERMEASURES.FLARE_MODE', 1) # 0 = OFF, 1 = SGL, 2 = PROG

	# Stab Aug
	pushSeqCmd(dt, 'INPUTCONTROLS.AFCS_ENGAGE_STAB_AUG_PITCH', 1)
	pushSeqCmd(dt, 'INPUTCONTROLS.AFCS_ENGAGE_STAB_AUG_ROLL', 1)
	pushSeqCmd(dt, 'INPUTCONTROLS.AFCS_ENGAGE_STAB_AUG_YAW', 1)

	# Oxygen
	pushSeqCmd(dt, 'OXYGENSYSTEM.OXYGENSYSTEM_Pilot_Set_Ox_Ratio', 0) # 0 = NORMAL OXYGEN, 1 = 100% OXYGEN
	pushSeqCmd(dt, 'OXYGENSYSTEM.OXYGENSYSTEM_Pilot_Set_Ox_Supply', 0) # 0 = ON, 1 = OFF
	pushSeqCmd(dt, 'OXYGENSYSTEM.OXYGENSYSTEM_RIO_Set_Ox_Ratio', 0) # 0 = NORMAL OXYGEN, 1 = 100% OXYGEN
	pushSeqCmd(dt, 'OXYGENSYSTEM.OXYGENSYSTEM_RIO_Set_Ox_Supply', 0) # 0 = ON, 1 = OFF

	# RDR MSL CW switch ... CW ON
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_CW_Switch', 2) # 0 = OFF, 1 = STBY, 2 = CW ON

	# Fuze switch
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_Arm_Switch', 2) # 0 = SAFE, 1 = NOSE, 2 = NOSE & TAIL, 3 = TAIL

	# Bomb quantity
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_SelectBombQty', 11) # 0 = P, 1 = S, 2 = C, 3 = 18, 4 = 12, 5 = 9, 6 = 6, 7 = 5, 8 = 4, 9 = 3, 10 = 2, 11 = 1

	# Arm gun
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_Gun_Arm', 1)

	# Master Arm
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_Master_Arm',  1)

	# Enable Jester.
	pushSeqCmd(dt, 'JESTER_WHEEL.JESTER_COMMAND_CREW_PRESENCE_AUTO', 1)
	pushSeqCmd(dt, 'JESTER_WHEEL.JESTER_COMMAND_CREW_PRESENCE_AUTO', 0)
	pushSeqCmd(dt, 'scriptSpeech', 'Jester enabled.')
	# Combat setup (fork addition); give Jester a moment to come back first.
	pushSeqCmd(3, '', '', 'Wait for Jester to be back.')
	pushCombatSetup(pushSeqCmd, dt)
	# Jester, radar to active.
	#pushSeqCmd(dt, 'F-4E/PLT_JESTER_COMMAND_RADAR_OPERATION_ACTIVE', 'TOGGLE')
	# Jester, radar auto-focus on.
	#pushSeqCmd(dt, 'F-4E/PLT_JESTER_COMMAND_RADAR_AUTO_FOCUS_ON', 'TOGGLE')

	pushModernAvionicsHud(pushSeqCmd, dt)
	pushExteriorLights(pushSeqCmd, dt)
	yield from pushRwrSetup(pushSeqCmd, helper, dt, cold=True)

	pushSeqCmd(dt, 'scriptSpeech', "Manual steps remaining: Lights, Radios.  If carrying drop tanks set External Tanks Feed switch.  Set takeoff trim, 2 units nose down.")

	return seq


def AutoStart(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.2

	pushSeqCmd = helper.makePushSeqCmd(seq)

	pushSeqCmd(0, '', '', "Running Auto Start sequence")

	if vars.get('time') == 'day':
		# Interior lights
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_RIGHT_WALL_INSTRUMENT_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # Also controls WSO panel.  0 = DIM, 1 = OFF, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		# Radar screen night filter
		pushSeqCmd(dt, 'RADAR.PILOT_DSCG_NIGHT_FILTER', 0) # 0 = Off, 1 = On
		# Exterior lights
		pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_MODE_SWITCH', 1) # 0 = STEADY, 1 = OFF, 2 = FLASH
	else:
		# Interior lights
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_RIGHT_WALL_INSTRUMENT_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # Also controls WSO panel.  0 = DIM, 1 = OFF, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		# Radar screen night filter
		pushSeqCmd(dt, 'RADAR.PILOT_DSCG_NIGHT_FILTER', 1) # 0 = Off, 1 = On
		# Exterior lights
		pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_MODE_SWITCH', 1) # 0 = STEADY, 1 = OFF, 2 = FLASH

	pushSeqCmd(dt, 'CANOPYCONTROLS.CANOPYCONTROLS_ActuatePilotCanopy', 0) # 0 = Close, 1 = Open

	# Radar altimeter ... ON, but leave bug at 0 ft
	pushSeqCmd(dt, 'RADARALTIMETER.RADAR_ALTIMETER_LowAltSet', 0.1)

	# DSCG screen mode switch
	pushSeqCmd(dt, 'RADAR.PILOT_DSCG_MODE', 0) # 0 = RADAR, 1 = OFF, 2 = TV

	# IFF
	pushSeqCmd(dt, 'IFF.PILOT_IFF_MASTER_Knob', 3) # 0 = OFF, 1 = STBY, 2 = LOW, 3 = NOR, 4 = EMER

	# Antiskid
	pushSeqCmd(dt, 'GEARANDHOOK.LANDING_GEAR_AntiSkid', 1)

	# Backup ADI
	pushSeqCmd(dt, 'EMERGENCYATTITUDEINDICATOR.EMERG_ADI_Cage', 0)

	# Sight mode
	pushSeqCmd(dt, 'HUD_AN_ASG_26.HUD_SelectHUDMode', 2) # 0 = OFF, 1 = STBY, 2 = CAGE, 3 = A/G, 4 = A/A, 5 = BIT 1, 6 = BIT 2

	# ADI flight director switch
	pushSeqCmd(dt, 'FLIGHTDIRECTORCOMPUTER.NAV_FUNCT_SEL_PANEL_FD_KNOB', 1)

	# Compass Sync knob ... SYNC for a few seconds, then release back to SLAVED
	pushSeqCmd(dt, 'COMPASSSYSTEM.PILOT_COMPASS_PILOT_MODE_SELECTOR_KNOB', 3) # 0 = COMP, 1 = DC, 2 = SLAVED, 3 = SYNC
	pushSeqCmd(4, 'COMPASSSYSTEM.PILOT_COMPASS_PILOT_MODE_SELECTOR_KNOB', 2) # 0 = COMP, 1 = DC, 2 = SLAVED, 3 = SYNC

	# CADC correction
	pushSeqCmd(dt, 'CADC.SPC_switch', 2) # 0 = OFF, 1 = NORM, 2 = RESET
	pushSeqCmd(4, 'CADC.SPC_switch', 1) # 0 = OFF, 1 = NORM, 2 = RESET

	# Stab Aug
	pushSeqCmd(dt, 'INPUTCONTROLS.AFCS_ENGAGE_STAB_AUG_PITCH', 1)
	pushSeqCmd(dt, 'INPUTCONTROLS.AFCS_ENGAGE_STAB_AUG_ROLL', 1)
	pushSeqCmd(dt, 'INPUTCONTROLS.AFCS_ENGAGE_STAB_AUG_YAW', 1)

	# Oxygen
	pushSeqCmd(dt, 'OXYGENSYSTEM.OXYGENSYSTEM_Pilot_Set_Ox_Ratio', 0) # 0 = NORMAL OXYGEN, 1 = 100% OXYGEN

	# RDR MSL CW switch ... CW ON
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_CW_Switch', 2) # 0 = OFF, 1 = STBY, 2 = CW ON

	# Master Arm
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_Master_Arm',  1)

	pushSeqCmd(dt, 'scriptSpeech', "Manual steps remaining: Lights, Radios.  If carrying drop tanks set External Tanks Feed switch.")

	return seq


def HotStart(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.2

	pushSeqCmd = helper.makePushSeqCmd(seq)

	pushSeqCmd(0, '', '', "Running Hot Start sequence")

	if vars.get('time') == 'day':
		# Interior lights
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_RIGHT_WALL_INSTRUMENT_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # Also controls WSO panel.  0 = DIM, 1 = OFF, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		# Radar screen night filter
		pushSeqCmd(dt, 'RADAR.PILOT_DSCG_NIGHT_FILTER', 0) # 0 = Off, 1 = On
		# Exterior lights
		pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_MODE_SWITCH', 1) # 0 = STEADY, 1 = OFF, 2 = FLASH
	else:
		# Interior lights
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_RIGHT_WALL_INSTRUMENT_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # Also controls WSO panel.  0 = DIM, 1 = OFF, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		# Radar screen night filter
		pushSeqCmd(dt, 'RADAR.PILOT_DSCG_NIGHT_FILTER', 1) # 0 = Off, 1 = On
		# Exterior lights
		pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_MODE_SWITCH', 1) # 0 = STEADY, 1 = OFF, 2 = FLASH

	# Sight mode
	pushSeqCmd(dt, 'HUD_AN_ASG_26.HUD_SelectHUDMode', 2) # 0 = OFF, 1 = STBY, 2 = CAGE, 3 = A/G, 4 = A/A, 5 = BIT 1, 6 = BIT 2

	# ADI flight director switch
	pushSeqCmd(dt, 'FLIGHTDIRECTORCOMPUTER.NAV_FUNCT_SEL_PANEL_FD_KNOB', 1)

	# Compass Sync knob ... SYNC for a few seconds, then release back to SLAVED
	pushSeqCmd(dt, 'COMPASSSYSTEM.PILOT_COMPASS_PILOT_MODE_SELECTOR_KNOB', 3) # 0 = COMP, 1 = DC, 2 = SLAVED, 3 = SYNC
	pushSeqCmd(4, 'COMPASSSYSTEM.PILOT_COMPASS_PILOT_MODE_SELECTOR_KNOB', 2) # 0 = COMP, 1 = DC, 2 = SLAVED, 3 = SYNC

	# CADC correction
	pushSeqCmd(dt, 'CADC.SPC_switch', 2) # 0 = OFF, 1 = NORM, 2 = RESET
	pushSeqCmd(4, 'CADC.SPC_switch', 1) # 0 = OFF, 1 = NORM, 2 = RESET

	# Countermeasures
	pushSeqCmd(dt, 'COUNTERMEASURES.CHAFF_MODE', 1) # 0 = OFF, 1 = SGL, 2 = MULT, 3 = PROG
	pushSeqCmd(dt, 'COUNTERMEASURES.FLARE_MODE', 1) # 0 = OFF, 1 = SGL, 2 = PROG

	# RDR MSL CW switch ... CW ON
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_CW_Switch', 2) # 0 = OFF, 1 = STBY, 2 = CW ON

	# Fuze switch
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_Arm_Switch', 2) # 0 = SAFE, 1 = NOSE, 2 = NOSE & TAIL, 3 = TAIL

	# Bomb quantity
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_SelectBombQty', 11) # 0 = P, 1 = S, 2 = C, 3 = 18, 4 = 12, 5 = 9, 6 = 6, 7 = 5, 8 = 4, 9 = 3, 10 = 2, 11 = 1

	# Arm gun
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_Gun_Arm', 1)

	# Master Arm
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_Master_Arm',  1)

	# Fork addition (user, 2026-12-11), the same by day and by night; the two light knobs override the day/night values set at the start of this script.
	# Interlock ... IN (up), unless the Modern Avionics mod is installed: the mod holds the switch at OUT itself and undoes any other position (user's choice 2026-12-11: leave it OUT then).
	if not modernAvionicsRadar():
		pushSeqCmd(dt, 'WEAPONS.WEAPONS_Interlock_Switch', 1) # 0 = OUT, 1 = IN
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_Gun_Rate', 1) # Gun rate ... LOW.  0 = HIGH, 1 = LOW
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_Jettison_Selection_Knob', 4) # Selective Jettison knob ... STORES (fully down).  Only pre-selects; PUSH TO JETT is never pressed.
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_SelectWeapon', 7) # Weapon Selector ... BOMBS
	pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(0)) # Console lights ... fully down
	pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(0.25)) # Instrument panel lights ... 25%

	# Jester drops chaff and flares himself, as after the cold starts.
	pushJesterCountermeasures(pushSeqCmd, dt)

	pushModernAvionicsHud(pushSeqCmd, dt)
	pushExteriorLights(pushSeqCmd, dt)
	yield from pushRwrSetup(pushSeqCmd, helper, dt, cold=False)

	pushSeqCmd(dt, 'scriptSpeech', "Manual steps remaining: Lights, Radios.  If carrying drop tanks set External Tanks Feed switch.")

	return seq


def AirStart(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.2

	pushSeqCmd = helper.makePushSeqCmd(seq)

	pushSeqCmd(0, '', '', "Running Air Start sequence")

	if vars.get('time') == 'day':
		# Interior lights
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_RIGHT_WALL_INSTRUMENT_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # Also controls WSO panel.  0 = DIM, 1 = OFF, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(1))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		# Radar screen night filter
		pushSeqCmd(dt, 'RADAR.PILOT_DSCG_NIGHT_FILTER', 0) # 0 = Off, 1 = On
		# Exterior lights
		pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_MODE_SWITCH', 1) # 0 = STEADY, 1 = OFF, 2 = FLASH
	else:
		# Interior lights
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.PILOT_RIGHT_WALL_INSTRUMENT_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # Also controls WSO panel.  0 = DIM, 1 = OFF, 2 = BRT
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(0.5))
		pushSeqCmd(dt, 'INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH', 1) # 0 = MED, 1 = DIM, 2 = BRT
		# Radar screen night filter
		pushSeqCmd(dt, 'RADAR.PILOT_DSCG_NIGHT_FILTER', 1) # 0 = Off, 1 = On
		# Exterior lights
		pushSeqCmd(dt, 'EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_MODE_SWITCH', 1) # 0 = STEADY, 1 = OFF, 2 = FLASH

	# Sight mode
	pushSeqCmd(dt, 'HUD_AN_ASG_26.HUD_SelectHUDMode', 2) # 0 = OFF, 1 = STBY, 2 = CAGE, 3 = A/G, 4 = A/A, 5 = BIT 1, 6 = BIT 2

	# ADI flight director switch
	pushSeqCmd(dt, 'FLIGHTDIRECTORCOMPUTER.NAV_FUNCT_SEL_PANEL_FD_KNOB', 1)

	# RDR MSL CW switch ... CW ON
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_CW_Switch', 2) # 0 = OFF, 1 = STBY, 2 = CW ON

	# Fuze switch
	# Air Start defaults to NOSE & TAIL.

	# Bomb quantity
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_SelectBombQty', 11) # 0 = P, 1 = S, 2 = C, 3 = 18, 4 = 12, 5 = 9, 6 = 6, 7 = 5, 8 = 4, 9 = 3, 10 = 2, 11 = 1

	# Arm gun
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_Gun_Arm', 1)

	# Master Arm
	pushSeqCmd(dt, 'WEAPONS.WEAPONS_Master_Arm',  1)

	pushSeqCmd(dt, 'scriptSpeech', "Manual steps remaining: Lights, Radios.  If carrying drop tanks set External Tanks Feed switch.")

	return seq

def readArg(helper, name):
	"""A cockpit argument (gauge needle, lamp) as a float, or None if DCS didn't give it.  Call in a live script, after a yield."""
	value = helper.read(f'arg.{name}', default=None)
	if isinstance(value, dict):
		value = value.get(f'arg.{name}')
	try:
		return float(value)
	except (TypeError, ValueError):
		return None


# Fork addition.  Where every pilot and WSO switch and selector knob sits in a cold aircraft, as a position index per control, by device.
# Recorded from a freshly spawned cold F-4E on 2026-12-06 (the whole recording is config/F-4E-cold-cockpit-snapshot.json).  Shutdown puts the cockpit back to these as its last step.
# Left out on purpose: throttles, start and ignition, ejection, jettison and emergency controls, gear, hook, drag chute, speed brake, seats, canopies, helmets, circuit breakers, and plain push buttons.
F4E_COLD_POSITIONS = {
	'ADI_ARU_11_A': {'MAINADI_reference_absolute': 1},
	'ARC164': {'ANTENNA_SELECTION_SWITCH': 1, 'RIO_UHF_AUX_Channel_Control_Knob': 0, 'RIO_UHF_COMM_CMD_Button': 0, 'RIO_UHF_Communication_Channel_Control_Knob': 0, 'RIO_UHF_Freq_Knob_DecHundreds': 0, 'RIO_UHF_Freq_Knob_DecOnes': 0, 'RIO_UHF_Freq_Knob_Ones': 0, 'RIO_UHF_Freq_Knob_Tens': 5, 'RIO_UHF_Mode_Selector_Knob': 0, 'RIO_UHF_Set_Channel_Pushbutton': 0, 'UHF_AUX_Channel_Control_Knob': 0, 'UHF_COMM_CMD_Button': 0, 'UHF_Communication_Channel_Control_Knob': 0, 'UHF_Freq_Knob_DecHundreds': 0, 'UHF_Freq_Knob_DecOnes': 0, 'UHF_FREQ_KNOB_HUNDREDS': 1, 'UHF_Freq_Knob_Ones': 0, 'UHF_Freq_Knob_Tens': 5, 'UHF_Mode_Selector_Knob': 0, 'UHF_MODE_SELECTOR_SWITCH': 0, 'UHF_Set_Channel_Pushbutton': 0, 'UHF_SQUELCH_SWITCH': 1, 'UHF_TONE_BUTTON': 0, 'UHF_WSO_FREQ_KNOB_HUNDREDS': 1, 'UHF_WSO_MODE_SELECTOR_SWITCH': 0, 'UHF_WSO_SQUELCH_SWITCH': 1, 'UHF_WSO_TONE_BUTTON': 0},
	'BAROMETRICALTIMETER': {'ALTIMETER_Mode': 1, 'ALTIMETER_Rio_Mode': 1},
	'CADC': {'SPC_switch': 1},
	'CNI_AN_ASQ_19A': {'RIO_TACAN_NAVIGATION_SELECTOR': 0},
	'COMPASSSYSTEM': {'PILOT_COMPASS_HEMISPHERE_SWITCH': 0, 'PILOT_COMPASS_PILOT_MODE_SELECTOR_KNOB': 2, 'PILOT_COMPASS_PILOT_SET_HDG_KNOB_PRESS': 0, 'PILOT_GYRO_FAST_ERECT_SWITCH': 0},
	'CONTROLSURFACES': {'CONTROLSURFACES_FlapsSlatsSwitch': 0, 'PILOT_RUDDER_TRIM_SWITCH': 1, 'PILOT_SLATS_OVERRIDE_COVER': 0, 'PILOT_SLATS_OVERRIDE_SWITCH': 0},
	'COUNTERMEASURES': {'CHAFF_BURST_COUNT': 0, 'CHAFF_BURST_INTERVAL': 3, 'CHAFF_MODE': 0, 'CHAFF_SALVO_COUNT': 0, 'CHAFF_SALVO_INTERVAL': 0, 'FLARE_BURST_COUNT': 0, 'FLARE_BURST_INTERVAL': 0, 'FLARE_MODE': 0, 'FLARES_SELECT': 0},
	'ECM': {'WSO_ECM_LEFT_MODE_KNOB': 1, 'WSO_ECM_RIGHT_MODE_KNOB': 1},
	'ELECTRICS': {'PILOT_L_GEN_SWITCH': 1, 'PILOT_R_GEN_SWITCH': 1, 'WSO_RIGHT_WALL_BATTERY_BYPASS_SWITCH': 0, 'WSO_RIGHT_WALL_INSTRUMENT_GROUND_POWER_SWITCH': 0},
	'ENGINECONTROLS': {'ENGINES_LeftMasterSwitch': 0, 'ENGINES_RightMasterSwitch': 0},
	'EO_TGT_DESIGNATOR_SYSTEM_AN_ASQ_153': {'PILOT_RANGE_INDICATOR_MODE_SELECTOR_SWITCH': 0, 'WSO_LASER_CODER_CONTROL_ENTER_BUTTON': 0, 'WSO_LASER_CODER_CONTROL_HUNDREDS_BUTTON': 0, 'WSO_LASER_CODER_CONTROL_ONES_BUTTON': 0, 'WSO_LASER_CODER_CONTROL_TENS_BUTTON': 0, 'WSO_LASER_CODER_CONTROL_THOUSANDS_BUTTON': 0, 'WSO_TGT_DESIGNATOR_ACQUISITION_MODE_SWITCH': 1, 'WSO_TGT_DESIGNATOR_BIT_BUTTON': 0, 'WSO_TGT_DESIGNATOR_BIT_STATUS_BUTTON': 0, 'WSO_TGT_DESIGNATOR_INS_OUT_BUTTON': 0, 'WSO_TGT_DESIGNATOR_LASER_READY_BUTTON': 0, 'WSO_TGT_DESIGNATOR_POWER_ON_BUTTON': 0, 'WSO_TGT_DESIGNATOR_STOW_BUTTON': 0, 'WSO_TGT_DESIGNATOR_WRCS_OUT_BUTTON': 0},
	'EXTERIOR_LIGHTS': {'LANDING_TAXI_LIGHTS_SWITCH': 1, 'PILOT_EXTERIOR_LIGHTS_PANEL_FUSELAGE_SWITCH': 1, 'PILOT_EXTERIOR_LIGHTS_PANEL_MODE_SWITCH': 0, 'PILOT_EXTERIOR_LIGHTS_PANEL_TAIL_SWITCH': 1, 'PILOT_EXTERIOR_LIGHTS_PANEL_WING_SWITCH': 1, 'PILOT_RIGHT_WALL_FORMATION_LIGHTS_MODE_SWITCH': 1},
	'FLIGHTDIRECTORCOMPUTER': {'NAV_FUNCT_SEL_PANEL_BRG_DIST_SELECTOR': 3, 'NAV_FUNCT_SEL_PANEL_FD_KNOB': 0, 'NAV_FUNCT_SEL_PANEL_SOURCE_MODE_SELECTOR': 2},
	'FuelControls': {'PILOT_FUEL_PANEL_LEFT_BOOST_PUMP_SWITCH': 0, 'PILOT_FUEL_PANEL_RIGHT_BOOST_PUMP_SWITCH': 0, 'PILOT_FUELSYS_AIR_REFUEL_SWITCH': 0, 'PILOT_FUELSYS_EXT_WING_TRANS_SWITCH': 1, 'PILOT_FUELSYS_FEED_TANK_CHECK_SWITCH': 0, 'PILOT_FUELSYS_INT_WING_DUMP_SWITCH': 0, 'PILOT_FUELSYS_INT_WING_TRANS_SWITCH': 0, 'PILOT_FUELSYS_REFUEL_SEL_COVER': 0, 'PILOT_FUELSYS_REFUEL_SEL_SWITCH': 0},
	'HUD_AN_ASG_26': {'HUD_AdjustShutter': 0, 'HUD_SelectHUDMode': 0},
	'ICS': {'PILOT_ICS_PANEL_AMPLIFIER_SELECTOR': 1, 'PILOT_ICS_PANEL_MIC_SWITCH': 1, 'PILOT_THROTTLE_MIC_SWITCH': 1, 'WSO_ICS_PANEL_AMPLIFIER_SELECTOR': 1, 'WSO_ICS_PANEL_MIC_SWITCH': 1, 'WSO_KY28_BAND_SWITCH': 1, 'WSO_KY28_MODE_KNOB': 0, 'WSO_THROTTLE_MIC_SWITCH': 1},
	'IFF': {'PILOT_IFF_AUDIO_LIGHT_SW': 1, 'PILOT_IFF_CODE_Knob': 0, 'PILOT_IFF_IDENT_MIC_SW': 1, 'PILOT_IFF_M1_SW': 1, 'PILOT_IFF_M2_SW': 1, 'PILOT_IFF_M3_SW': 1, 'PILOT_IFF_M4_SW': 1, 'PILOT_IFF_MASTER_Knob': 0, 'PILOT_IFF_MC_SW': 1, 'PILOT_IFF_MODE1_CODE_ONES': 0, 'PILOT_IFF_MODE1_CODE_TENS': 0, 'PILOT_IFF_MODE3_CODE_HUNDREDS': 0, 'PILOT_IFF_MODE3_CODE_ONES': 0, 'PILOT_IFF_MODE3_CODE_TENS': 0, 'PILOT_IFF_MODE3_CODE_THOUSANDS': 0},
	'IFF_INTERROGATOR_AN_APX_80A': {'WSO_IFF_APX_PANEL_CODE_HUNDREDS_DEC_BUTTON': 0, 'WSO_IFF_APX_PANEL_CODE_HUNDREDS_INC_BUTTON': 0, 'WSO_IFF_APX_PANEL_CODE_MODE_DEC_BUTTON': 0, 'WSO_IFF_APX_PANEL_CODE_MODE_INC_BUTTON': 0, 'WSO_IFF_APX_PANEL_CODE_ONES_DEC_BUTTON': 0, 'WSO_IFF_APX_PANEL_CODE_ONES_INC_BUTTON': 0, 'WSO_IFF_APX_PANEL_CODE_TENS_DEC_BUTTON': 0, 'WSO_IFF_APX_PANEL_CODE_TENS_INC_BUTTON': 0, 'WSO_IFF_APX_PANEL_CODE_THOUSANDS_DEC_BUTTON': 0, 'WSO_IFF_APX_PANEL_CODE_THOUSANDS_INC_BUTTON': 0, 'WSO_IFF_APX_PANEL_COMBAT_TREE_MODE_2_SWITCH': 0, 'WSO_IFF_APX_PANEL_COMBAT_TREE_MODE_3_SWITCH': 0},
	'INPUTCONTROLS': {'AFCS_ENGAGE_AFCS': 0, 'AFCS_ENGAGE_ALT': 0, 'AFCS_ENGAGE_STAB_AUG_PITCH': 0, 'AFCS_ENGAGE_STAB_AUG_ROLL': 0, 'AFCS_ENGAGE_STAB_AUG_YAW': 0},
	'INS_AN_ASN_63': {'INS_WSO_ALIGN_MODE_COVER': 1, 'INS_WSO_ALIGN_MODE_SWITCH': 1, 'INS_WSO_POWER_KNOB': 0},
	'INTERIOR_LIGHTS': {'PILOT_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH': 1, 'PILOT_COCKPIT_LIGHTS_WHITE_FLOODLIGHT_SWITCH': 0, 'PILOT_RIGHT_WALL_INSTRUMENT_FLOODLIGHT_BRIGHTNESS_SWITCH': 1, 'WSO_COCKPIT_LIGHTS_CONSOLE_FLOODLIGHT_BRIGHTNESS_SWITCH': 1, 'WSO_COCKPIT_LIGHTS_STANDBY_COMPASS_SWITCH': 0, 'WSO_COCKPIT_LIGHTS_WHITE_FLOODLIGHT_SWITCH': 0},
	'MACHANDSPEEDINDICATOR': {'AIRSPEED_KnobSwitch': 0, 'AIRSPEED_Rio_KnobSwitch': 0},
	'NavigationComputer_AN_ASN_46A': {'RIO_NAV_COMP_FUNCTION_SELECTOR_KNOB': 0, 'RIO_NAV_COMP_POS_LATITUDE_KNOB_PRESS': 0, 'RIO_NAV_COMP_POS_LONGITUDE_KNOB_PRESS': 0, 'RIO_NAV_COMP_POSITION_UPDATE_SWITCH': 1, 'RIO_NAV_COMP_RIO_MAG_VAR_KNOB_PRESS': 0},
	'OXYGENSYSTEM': {'OXYGENSYSTEM_Pilot_Set_Ox_Pressure': 1, 'OXYGENSYSTEM_Pilot_Set_Ox_Ratio': 1, 'OXYGENSYSTEM_Pilot_Set_Ox_Supply': 1, 'OXYGENSYSTEM_RIO_Set_Ox_Pressure': 1, 'OXYGENSYSTEM_RIO_Set_Ox_Ratio': 1, 'OXYGENSYSTEM_RIO_Set_Ox_Supply': 1},
	'PITOTSTATIC': {'Pitot_Heat_Switch': 0},
	'RADAR': {'PILOT_DSCG_MODE': 0, 'PILOT_DSCG_NIGHT_FILTER': 0, 'RADAR_ANTENNA_HAND_CONTROL_CHALLENGE': 0, 'RADAR_ANTENNA_HAND_CONTROL_ELEVATION': 1, 'RADAR_Display_Knob_RIO': 0, 'RADAR_Mode_Knob_RIO': 0, 'RADAR_Power_Knob_RIO': 0, 'RADAR_Pulse_Knob_WSO': 1, 'RADAR_Range_Knob_RIO': 0, 'RADAR_Scan_Switch': 0, 'RADAR_SCREEN_MODE': 0, 'RADAR_WSO_ASPECT_KNOB': 0, 'RADAR_WSO_MANUEVER_SWITCH': 0, 'RADAR_WSO_METER_SELECTOR_KNOB': 6, 'RADAR_WSO_METER_SWITCH': 0, 'RADAR_WSO_POLAR_SWITCH': 1, 'RADAR_WSO_STAB_SWITCH': 1, 'RADAR_WSO_TRACK_SWITCH': 1, 'RADAR_WSO_VC_KNOB': 0, 'RADAR_WSO_VC_SWITCH': 0, 'WSO_AIR_TO_AIR_BUTTON': 0},
	'RWR_INTERFACE': {'PILOT_RWR_AAA_DEFEAT': 0, 'PILOT_RWR_AAA_GCI': 0, 'PILOT_RWR_ACTIVITY': 0, 'PILOT_RWR_AI': 0, 'PILOT_RWR_E_BAND': 0, 'PILOT_RWR_G_BAND': 0, 'PILOT_RWR_I_BAND': 0, 'PILOT_RWR_LORO': 0, 'PILOT_RWR_MISSILE_LAUNCH': 0, 'PILOT_RWR_SYSTEM_POWER': 0, 'WSO_RWR_AAA_DEFEAT': 0, 'WSO_RWR_AAA_GCI': 0, 'WSO_RWR_ACTIVITY': 0, 'WSO_RWR_AI': 0, 'WSO_RWR_E_BAND': 0, 'WSO_RWR_G_BAND': 0, 'WSO_RWR_I_BAND': 0, 'WSO_RWR_LORO': 0, 'WSO_RWR_MISSILE_LAUNCH': 0, 'WSO_RWR_SYSTEM_POWER': 0},
	'TACAN_AN_ARN_118': {'RIO_TACAN_CHAN_Ones': 4, 'RIO_TACAN_CHAN_TensAndMore': 12, 'RIO_TACAN_CHAN_XY': 0, 'RIO_TACAN_Function_Selector': 0, 'TACAN_CHAN_Ones': 4, 'TACAN_CHAN_TensAndMore': 12, 'TACAN_CHAN_XY': 0, 'TACAN_Function_Selector': 0, 'TACAN_PILOT_COMMAND': 0, 'TACAN_RIO_COMMAND': 0},
	'TODO': {'AUTO_CLEAR_SWITCH': 0, 'BAND_SWITCH': 0, 'PILOT_DCU_PANEL_ARM_CL_SWITCH': 0, 'PILOT_DCU_PANEL_ARM_LI_SWITCH': 0, 'PILOT_DCU_PANEL_ARM_LO_SWITCH': 0, 'PILOT_DCU_PANEL_ARM_RI_SWITCH': 0, 'PILOT_DCU_PANEL_ARM_RO_SWITCH': 0, 'PILOT_DCU_PANEL_ARM_SLIDER_SWITCH': 0, 'PILOT_DCU_PANEL_MODE_KNOB': 0, 'PILOT_DSCG_OPR_ERASE_KNOB': 0, 'PILOT_ENGINE_DEICE_SWITCH': 0, 'PILOT_ENGINE_PANEL_DVST_SWITCH': 0, 'PILOT_ENGINE_PANEL_LCOSS_SWITCH': 0, 'PILOT_GUN_CAMERA_BUTTON': 0, 'PILOT_GUN_CAMERA_SWITCH': 0, 'PILOT_RAIN_REMOVAL_SWITCH': 0, 'TARGET_CONTRAST_SWITCH': 1, 'TEMP_CONTROL_SWITCH': 0, 'WSO_ANTENNA_CONTROL_PANEL_BORESIGHT_BUTTON': 0, 'WSO_CORRECTION_SWITCH': 1, 'WSO_GUN_CAMERA_SWITCH': 0, 'WSO_IFF_APX_PANEL_ANTIJAM_SWITCH': 0, 'WSO_IFF_APX_PANEL_MODE_4_SWITCH': 1, 'WSO_PULSE_SEL_SWITCH': 1},
	'VOR_ILS': {'PILOT_ILS_PANEL_FREQ_DECIMALS_KNOB': 0, 'PILOT_ILS_PANEL_FREQ_HUNDREDS_KNOB': 0},
	'WEAPONS': {'CURSOR_CTRL_PANEL_WSO_ALONG_TRACK_THUMBWHEEL': 1, 'CURSOR_CTRL_PANEL_WSO_CROSS_TRACK_THUMBWHEEL': 1, 'CURSOR_CTRL_PANEL_WSO_FREEZE_BUTTON': 0, 'CURSOR_CTRL_PANEL_WSO_TGT_INSERT_BUTTON': 0, 'LABS_AURAL_TONE_SWITCH': 1, 'TGT_MSL_SWITCH': 0, 'WEAPON_DELIV_PANEL_WSO_ACTIVATE_SWITCH': 0, 'WEAPON_DELIV_PANEL_WSO_RANGE_SWITCH': 0, 'WEAPON_DELIV_PANEL_WSO_TGT_FIND_SWITCH': 0, 'WEAPONS_Arm_Switch': 0, 'WEAPONS_Armament_Safety_Override': 0, 'WEAPONS_ARR': 0, 'WEAPONS_BombIntervalSwitch': 0, 'WEAPONS_Cage': 0, 'WEAPONS_CTR_Arm': 0, 'WEAPONS_CW_Switch': 0, 'WEAPONS_Gun_Arm': 0, 'WEAPONS_Gun_Rate': 0, 'WEAPONS_Interlock_Switch': 0, 'WEAPONS_LI_Arm': 0, 'WEAPONS_LO_Arm': 0, 'WEAPONS_Master_Arm': 0, 'WEAPONS_RI_Arm': 0, 'WEAPONS_RO_Arm': 0, 'WEAPONS_SelectBombQty': 0, 'WEAPONS_SelectDeliveryMode': 5, 'WEAPONS_SelectWeapon': 3, 'WEAPONS_WRCS_Delivery_Mode': 0},
	'WSO_FRONT_PANEL': {'WSO_VIDEO_SELECT_WEAPON_ASQ_153_SWITCH': 0},
}


# Fork addition.  Two ways to shut down: the module's own Auto Stop, or (Method: Manual checklist) the manual's After Landing, Engine Shutdown (Pilot and WSO) and Before Leaving Cockpit checklists, run from the parking spot with both engines at idle.
# Left to the pilot: STAB trim, raising the seats, the AVTR tape, the Mode 4 HOLD, and the defog handle (not simulated).
def Shutdown(config, vars, helper, *args, **kwargs):
	seq = []
	# Every switch below is set straight to a position, so they can go out quickly.  Raise dt if one ever gets missed.
	dt = 0.1

	pushSeqCmd = helper.makePushSeqCmd(seq)

	def press(control, delay=dt):
		pushSeqCmd(delay, control, 1)
		pushSeqCmd(dt, control, 0)

	pushSeqCmd(0, '', '', "Running Shutdown sequence")

	if vars.get('method') != 'checklist':
		# The module's own automated shutdown: the Auto Stop command (LWin+End) of its AUTO_START device, which runs inside F-4E-Avionics.dll (F4EAvionics::DCS_AutoStartStop).
		# Its steps can't be read out of the DLL, so it is started here and left to run: this script can't tell when it has finished.
		press('AUTO_START.PILOT_AUTO_STOP')
		pushSeqCmd(dt, 'scriptSpeech', 'Module auto stop started.')
		return seq

	yield # A live script, so lamps and RPM can be read from DCS.

	# Disable Jester for the shutdown, so he doesn't work against the switches below.  He is enabled again as the last step.
	press('JESTER_WHEEL.JESTER_COMMAND_CREW_PRESENCE_DISABLED')

	# Wheels ... CHOCKED.  Asked first, while the engines still power the intercom; the crew chief places them while the rest runs.
	pushSeqCmd(dt, 'scriptSpeech', 'Crew Chief, place wheel chocks.')
	press('JESTER_WHEEL.CREW_CHIEF_COMMAND_WHEEL_CHOCKS_PLACE')

	# The RWR and target pod power buttons are toggles, so only press one whose power lamp is lit.
	if (readArg(helper, 'PILOT_LIGHT_APR36_POWER') or 0) > 0:
		press('RWR_INTERFACE.PILOT_RWR_SYSTEM_POWER') # RWR ... OFF
	if (readArg(helper, 'WSO_TGT_DESIGNATOR_LIGHT_POWER_ON') or 0) > 0:
		press('EO_TGT_DESIGNATOR_SYSTEM_AN_ASQ_153.WSO_TGT_DESIGNATOR_POWER_ON_BUTTON') # Target Designator ... OFF

	# Drag Chute ... JETTISON (does nothing unless it is still deployed)
	press('GEARANDHOOK.PARACHUTE_RELEASE')

	for control, value in (
		# After Landing
		('GEARANDHOOK.LANDING_GEAR_AntiSkid', 0), # Anti Skid ... OFF
		('EXTERIOR_LIGHTS.LANDING_TAXI_LIGHTS_SWITCH', 1), # 0 = TAXI, 1 = OFF, 2 = LANDING
		('CONTROLSURFACES.CONTROLSURFACES_FlapsSlatsSwitch', 0), # 0 = NORM, 1 = OUT, 2 = OUT & DOWN
		('COUNTERMEASURES.CHAFF_MODE', 0), # 0 = OFF, 1 = SGL, 2 = MULT, 3 = PROG
		('COUNTERMEASURES.FLARE_MODE', 0), # 0 = OFF, 1 = SGL, 2 = PROG
		('ECM.WSO_ECM_LEFT_MODE_KNOB', 0), # 0 = OFF, 1 = STBY, 2 = XMIT 1, 3 = XMIT 2, 4 = BOTH
		('ECM.WSO_ECM_RIGHT_MODE_KNOB', 0),
		('RADAR.RADAR_Power_Knob_RIO', 0), # 0 = OFF, 1 = TEST, 2 = STBY, 3 = OPR, 4 = EMER
		('RADAR.RADAR_SCREEN_MODE', 0), # 0 = OFF, 1 = STBY, 2 = DSCG TEST, 3 = RDR BIT, 4 = RDR, 5 = TV
		('RADAR.PILOT_DSCG_MODE', 1), # 0 = RADAR, 1 = OFF, 2 = TV
		('WEAPONS.WEAPONS_CW_Switch', 0), # 0 = OFF, 1 = STBY, 2 = CW ON
		('INPUTCONTROLS.AFCS_ENGAGE_STAB_AUG_PITCH', 0),
		('INPUTCONTROLS.AFCS_ENGAGE_STAB_AUG_ROLL', 0),
		('INPUTCONTROLS.AFCS_ENGAGE_STAB_AUG_YAW', 0),
		('FuelControls.PILOT_FUELSYS_INT_WING_DUMP_SWITCH', 0), # 0 = NORMAL, 1 = DUMP
		('TODO.PILOT_ENGINE_DEICE_SWITCH', 0), # Engine Anti-Ice ... NORMAL
		('RADARALTIMETER.RADAR_ALTIMETER_LowAltSet', -0.2), # Radar Altimeter ... OFF (fully counter-clockwise)
		('ADI_ARU_11_A.MAINADI_reference_absolute', 1), # 0 = PRIM, 1 = STBY
		('TODO.PILOT_RAIN_REMOVAL_SWITCH', 0),
		('PITOTSTATIC.Pitot_Heat_Switch', 0),
		('IFF.PILOT_IFF_MASTER_Knob', 0), # 0 = OFF, 1 = STBY, 2 = LOW, 3 = NOR, 4 = EMER
		('TODO.TEMP_CONTROL_KNOB', 0.5), # Temperature ... 12 o'clock
		('TACAN_AN_ARN_118.TACAN_Function_Selector', 0), # TACAN ... OFF
		('TACAN_AN_ARN_118.RIO_TACAN_Function_Selector', 0),
		('EXTERIOR_LIGHTS.PILOT_RIGHT_WALL_FORMATION_LIGHTS_MODE_SWITCH', 1), # 0 = momentary, 1 = OFF, 2 = ON
		('HUD_AN_ASG_26.HUD_SelectHUDMode', 0), # 0 = OFF, 1 = STBY, 2 = CAGE, 3 = A/G, 4 = A/A, 5 = BIT 1, 6 = BIT 2
		('HUD_AN_ASG_26.HUD_AdjustReticle', 0), # Sight reticle depression ... 0 mils (the cold starts set 40)
		('HUD_AN_ASG_26.HUD_AdjustShutter', 1), # Sight Shutter ... CLOSED, 0 = Open, 1 = Close
		# Weapons safe
		('WEAPONS.WEAPONS_Master_Arm', 0),
		('WEAPONS.WEAPONS_Gun_Arm', 0),
		('WEAPONS.WEAPONS_Arm_Switch', 0), # 0 = SAFE, 1 = NOSE, 2 = NOSE & TAIL, 3 = TAIL
		# Exterior lights ... OFF
		('EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_FUSELAGE_SWITCH', 1), # 0 = DIM, 1 = OFF, 2 = BRT
		('EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_TAIL_SWITCH', 1),
		('EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_WING_SWITCH', 1),
		('EXTERIOR_LIGHTS.PILOT_EXTERIOR_LIGHTS_PANEL_MODE_SWITCH', 1), # 0 = STEADY, 1 = OFF, 2 = FLASH
		# Backup ADI ... caged
		('EMERGENCYATTITUDEINDICATOR.EMERG_ADI_Cage', 1),
		# Engine Shutdown (WSO)
		('INS_AN_ASN_63.INS_WSO_POWER_KNOB', 0), # 0 = OFF, 1 = STBY, 2 = ALIGN, 3 = NAV
		('NavigationComputer_AN_ASN_46A.RIO_NAV_COMP_FUNCTION_SELECTOR_KNOB', 0), # 0 = OFF, 1 = STBY, 2 = TGT1, 3 = TGT2, 4 = RESET
		# Open both canopies while the engines still supply air.
		('CANOPYCONTROLS.CANOPYCONTROLS_ActuatePilotCanopy', 1), # 0 = Close, 1 = Open
		('CANOPYCONTROLS.CANOPYCONTROLS_ActuateCopilotCanopy', 1),
		# UHF Radio ... OFF
		('ARC164.UHF_Mode_Selector_Knob', 0), # 0 = OFF, 1 = T/R, 2 = T/R+G, 3 = ADF+G, 4 = ADF, 5 = GUARD
		('ARC164.RIO_UHF_Mode_Selector_Knob', 0),
	):
		pushSeqCmd(dt, control, value)

	# Right Throttle ... OFF, then Left Throttle ... OFF.
	# The idle detent control is a toggle (the cold starts press it to bring a throttle up to idle), so only press it for an engine that is turning, and check the RPM falls.
	def stopEngine(side):
		tachometer = f'ENGINES_TACHOMETER_{side.upper()}_GAUGE' # RPM as a fraction: idle is about 0.65
		before = readArg(helper, tachometer)
		if before is not None and before < 0.2:
			pushSeqCmd(0, '', '', f'{side} engine is already stopped.')
			return
		press(f'ENGINECONTROLS.ENGINES_IdleStop{side}_TOGGLE') # OFF/IDLE toggle: press and release, as when this stopped the engines in-sim.
		pushSeqCmd(4, '', '', f'Wait for the {side.lower()} engine to spool down.')
		yield
		after = readArg(helper, tachometer)
		if before is not None and after is not None and after > before - 0.05:
			# Not falling yet.  Seen 2026-12-09: the warning played for both engines although both did stop, so give the engine longer before saying anything.
			pushSeqCmd(8, '', '', f'{side} engine RPM has not dropped yet, waiting longer.')
			yield
			after = readArg(helper, tachometer)
			if after is not None and after > before - 0.05:
				pushSeqCmd(0, 'scriptSpeech', f'{side} engine is still running. Move the {side.lower()} throttle to off.')

	# Both throttles pulled fully back and held there while the engines are stopped (user, 2026-12-11), so a physical throttle that is forward or being moved can't keep an engine running.
	# The same held sim command the C-130J cold start uses; on this axis 1.0 is the idle end (the C-130J's ground idle is 0.678) and -1.0 is full power.
	pushSeqCmd(dt, 'scriptSimCommand', 'iCommandPlaneThrustCommon', 'Throttles to idle and held', value=1.0, hold=True)
	pushSeqCmd(1.5, '', '', 'Wait for the throttles to reach idle.')

	yield # Send the switches above, then read the RPM.
	yield from stopEngine('Right')
	yield from stopEngine('Left')

	# Let go of the throttles again.
	pushSeqCmd(dt, 'scriptSimCommand', 'iCommandPlaneThrustCommon', release=True)

	# Generators ... OFF
	pushSeqCmd(dt, 'ELECTRICS.PILOT_R_GEN_SWITCH', 1) # 0 = EXTERNAL, 1 = OFF, 2 = GEN
	pushSeqCmd(dt, 'ELECTRICS.PILOT_L_GEN_SWITCH', 1)

	# Engine Master Switches ... OFF.  After the throttles: the master switches arm the fuel shutoff valves, which stay open if the switches go off first.
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_LeftMasterSwitch', 0)
	pushSeqCmd(dt, 'ENGINECONTROLS.ENGINES_RightMasterSwitch', 0)

	# Take off helmet.
	pushSeqCmd(dt, 'COCKPITMECHANICS.HIDE_HELMET_PILOT', 1) # 0 = Helmet On, 1 = Helmet Off

	# Last of all, every pilot and WSO switch and selector knob back to where a cold aircraft has it (F4E_COLD_POSITIONS), so the next cold start begins from the same cockpit.
	# This also covers Before Leaving Cockpit (oxygen at 100%, supply off) and overrides a few of the positions set above with the recorded ones (the jammers go to STBY, as they are in a cold aircraft).
	pushSeqCmd(dt, 'scriptSpeech', 'Resetting the cockpit.')
	for device, positions in F4E_COLD_POSITIONS.items():
		for control, position in positions.items():
			pushSeqCmd(0.03, f'{device}.{control}', position)
	# The knobs that turn freely have no position index.  These are the ones the scripts move, with their recorded cold values.
	for control, value in (
		('WEAPONS.WEAPONS_Jettison_Selection_Knob', 0), # kept out of the table with the jettison controls; only the selector, not the button
		('EXTERIOR_LIGHTS.PILOT_RIGHT_WALL_FORMATION_LIGHTS_BRIGHTNESS_KNOB', 0.5),
		('INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(0)),
		('INTERIOR_LIGHTS.PILOT_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(0)),
		('INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_INSTRUMENT_PANEL_BRIGHTNESS_KNOB', int16(0)),
		('INTERIOR_LIGHTS.WSO_COCKPIT_LIGHTS_CONSOLE_BRIGHTNESS_KNOB', int16(0)),
		('HUD_AN_ASG_26.HUD_AdjustReticle', 0),
		('RADAR.RADAR_SCREEN_BRTNESS', 0), # WSO radar screen brightness
		('RADAR.RADAR_SCREEN_CONTRAST', 0), # and the other knobs the cold start turns up
		('RADAR.RADAR_SCREEN_RNG', 0),
		('RADAR.RADAR_SCREEN_OFS', 0),
		('RWR_INTERFACE.PILOT_RWR_KNOB', 0),
		('RWR_INTERFACE.PILOT_APR_AUDIO_KNOB', 0),
	):
		pushSeqCmd(dt, control, value)

	# With the Modern Avionics mod its own radar and RWR controls go back to their cold positions too (the stock commands above don't reach them).
	if modernAvionicsRadar():
		for control in ('RADAR_POWER', 'SCREEN_MODE', 'SCREEN_BRIGHTNESS', 'SCREEN_CONTRAST', 'RANGE_CURSOR_BRIGHTNESS', 'OFFSET_CURSOR_BRIGHTNESS', 'GRID_BRIGHTNESS', 'SCALE_BRIGHTNESS', 'RWR_SCREEN_BRIGHTNESS', 'RWR_AUDIO_VOLUME'):
			pushSeqCmd(dt, f'MODERN_F4E.{control}', 0.0)

	# Enable Jester again.
	press('JESTER_WHEEL.JESTER_COMMAND_CREW_PRESENCE_AUTO')

	pushSeqCmd(dt, 'scriptSpeech', 'Shutdown complete.')

	return seq
