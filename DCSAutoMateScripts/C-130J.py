import math
import re

# BSC CRATES (2026-12-22, asked for by the user): the crates of the BSC servers' menu F10 > Logistics > Crates, as (name, Supplies it costs the zone, keys from Crates down).  See BscCrates.
# From the menu recorded in the user's own BSC Syria tracks (C-130J), the same in every recording.
BSC_CRATES = {
	'supply500': ('Supply Crate', 500, (1, 1)),
	'supply1000': ('Supply Crate', 1000, (1, 2)),
	'supply2000': ('Supply Crate', 2000, (1, 3)),
	'supply10000': ('Supply Container', 10000, (1, 4)),
	'spareParts': ('FARP Spare Parts', 1000, (1, 5, 1)),
	'fuelCrate': ('FARP Fuel Crate', 1000, (1, 5, 2)),
	'munitions': ('FARP Munitions Crate', 1000, (1, 5, 3)),
	'landingPad': ('FARP Landing pad', 2000, (2, 1)),
	'radar': ('FARP Radar', 2000, (2, 2)),
	'ammoCache': ('FARP Ammo Cache', 500, (2, 3)),
	'fuelCache': ('FARP Fuel Cache', 500, (2, 4)),
	'hospital': ('FARP Field hospital', 1000, (2, 5)),
	'command': ('FARP Command center', 1500, (2, 6)),
	'generator': ('FARP Generator', 2000, (2, 7)),
	'satellite': ('FARP Satellite Uplink', 1000, (2, 8)),
	'forkLift': ('FARP Fork Lift', 500, (2, 9)),
	'hawk': ('SAM Hawk Site', 3000, (3, 1)),
	'irist': ('SAM IRIS-T Site', 4000, (3, 2)),
	'nasams': ('SAM NASAMS Site', 2000, (3, 3)),
	'rapier': ('SAM Rapier Site', 1000, (3, 4)),
	'patriot': ('SAM Patriot Site', 5000, (3, 5)),
	'roland': ('SAM Roland Site', 750, (3, 6)),
	'construction': ('SAM Construction Parts', 500, (3, 7)),
}
BSC_CRATE_OPTIONS = {crate: f'{name} ({cost})' for crate, (name, cost, keys) in BSC_CRATES.items()}
BSC_CRATE_COUNTS = {str(count): str(count) for count in range(1, 11)}


# Return a Dictionary of script data.  The 'scripts' key is a list of scripts that users will be selecting from.  Each script has an associated 'function', which is the name of the function in this file that will be called to generate the command sequence, and a dictionary of 'vars' that the user will be prompted to choose from before running the script, and will be passed into the sequence generating function.
def getScriptData():
	return {
		'moduleName': 'C-130J-30',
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
					'electronicCircuitBreakers': {
						'label': 'Electronic Circuit Breakers',
						'options': {
							'reset': 'Reset',
							'dontReset': 'Don\'t Reset',
						},
					},
					'apu': {
						'label': 'APU',
						'options': {
							'leaveOn': 'Leave on at the end',
							'turnOff': 'Turn off at the end',
						},
					},
					'externalTanks': {
						'label': 'External Tanks (only with tanks fitted)',
						'options': {
							'leaveOff': 'Leave transfer off',
							'toMains': 'Transfer to main tanks',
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
					'apu': {
						'label': 'APU',
						'options': {
							'leaveOn': 'Leave on at the end',
							'turnOff': 'Turn off at the end',
						},
					},
					'externalTanks': {
						'label': 'External Tanks (only with tanks fitted)',
						'options': {
							'leaveOff': 'Leave transfer off',
							'toMains': 'Transfer to main tanks',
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
				'name': 'WIP MOAB Drop',
				'function': 'MoabDrop',
				'vars': {
					# Both lists are the waypoints on the pilot CNI's ACT LEGS pages, read when the script is selected (select it again to refresh).
					'pi': {
						'label': 'MOAB PI',
						'type': 'dropdown',
						'function': 'getCniWaypoints',
					},
					'runInFrom': {
						'label': 'Run In From',
						'type': 'dropdown',
						'function': 'getCniRunInWaypoints',
					},
					'releaseIas': {
						'label': 'Release IAS (kt)',
						'type': 'text',
						'default': '140',
					},
					'dropAlt': {
						'label': 'Drop Altitude (ft)',
						'type': 'text',
						'default': '10000',
					},
					'release': {
						'label': 'Release',
						'options': {
							'auto': 'Automatic (ramp, CAUTION, JUMP)',
							'manual': 'Manual',
						},
					},
				},
			},
			{
				'name': 'WIP CARP Airdrop',
				'function': 'CarpAirdrop',
				'vars': {
					# Every input is one entry of CARP INIT 1/5 to 4/5 as the user manual describes it, under the name the CNI gives it.  All cargo is dropped as CDS.
					# A blank box leaves that CNI field as it is, unless it says what fills it in.  The waypoint lists are read from the pilot CNI's ACT LEGS pages when the script is selected (select it again to refresh).
					'pi': {'label': 'PI Waypoint', 'type': 'dropdown', 'function': 'getCarpPiWaypoints'},
					# RUN IN CRS is the course from this waypoint to the PI.
					'runInFrom': {'label': 'Run In From', 'type': 'dropdown', 'function': 'getCarpRunInWaypoints'},
					# CARP INIT 1/5: the drop zone.  Its length and where the PI lies in it are fixed (CARP_DROP_ZONE): the first item is aimed at the PI waypoint whatever they are.
					# All three default to 2 NM, which the user found works best for now (2026-11-30).
					'sdDist': {'label': 'SD DIST (NM)', 'type': 'text', 'default': '2'},
					'tpDist': {'label': 'TP DIST (NM)', 'type': 'text', 'default': '2'},
					'dzEsc': {'label': 'DZ ESC (NM)', 'type': 'text', 'default': '2'}, # the CNI has 0.5 until one is entered
					# CARP INIT 2/5: the load.  The CNI has ballistics for these two chutes, and takes 1 to 3 of them on each item (tried in game: /4 and up answer INVALID ENTRY).
					'chute': {'label': 'CHUTE', 'options': {'G-12D': 'G-12D', 'G-12E': 'G-12E'}},
					'chuteCount': {'label': 'CHUTE # (per item)', 'options': {str(count): str(count) for count in range(1, 4)}},
					'cas': {'label': 'CAS (kt)', 'type': 'text', 'default': '140'}, # the CNI's own default for a CDS load
					'fusSta': {'label': 'FUS STA', 'type': 'text', 'default': ''}, # where the first item sits in the bay; the CNI has 1017 until one is entered
					# Only a CDS load's three choices can be told apart on the page (see carpReleaseSelected), which is all this script drops.
					'releaseSys': {
						'label': 'RELEASE SYS',
						'options': {
							NO_WAYPOINT: 'Leave as is',
							'NA': 'NA',
							'CRS': 'CRS',
							'TOW': 'TOW',
						},
					},
					# The two halves of ELEM WT/QTY: the weight of one item, and how many are dropped.
					'elemWeight': {'label': 'ELEM WT (lb)', 'type': 'text', 'default': ''},
					'qty': {'label': 'QTY', 'type': 'text', 'default': '1'},
					# CARP INIT 4/5: the vertical profile.  MIN DROP HT is the CNI's own figure for the chute unless one is typed; a blank DZ ELEV is the PI waypoint's elevation.
					# A blank DROP ALTITUDE is the minimum drop altitude: MIN DROP HT above DZ ELEV.
					'dropAlt': {'label': 'DROP ALTITUDE (min)', 'type': 'text', 'default': ''},
					'minDropHeight': {'label': 'MIN DROP HT (CNI)', 'type': 'text', 'default': ''},
					'dzElev': {'label': 'DZ ELEV (PI elev)', 'type': 'text', 'default': ''},
					# CARP INIT 3/5: the weather.  Blank: the temperatures from the aircraft's SAT, the altimeter from the mission's QNH.  The winds come from DCS (see WINDS below).
					'altTemp': {'label': 'ALT TEMP C (SAT)', 'type': 'text', 'default': ''},
					'sfcTemp': {'label': 'SFC TEMP C (SAT)', 'type': 'text', 'default': ''},
					'altimeter': {'label': 'ALTIMETER (QNH)', 'type': 'text', 'default': ''},
					# Mission wind (asked for by the user, 2026-12-22): see carpFallWinds.  No wind is the still air drop this script always made before.
					'wind': {
						'label': 'WINDS',
						'options': {
							'mission': 'Mission wind (from DCS)',
							'none': 'No wind (still air)',
						},
					},
					'release': {
						'label': 'COMPUTER DROP',
						'options': {
							'auto': 'AUTO, and run the drop checklist',
							'manual': 'Set up the CNI only',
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
			#		'apu': {
			#			'label': 'APU',
			#			'options': {
			#				'leaveOn': 'Leave on at the end',
			#				'turnOff': 'Turn off at the end',
			#			},
			#		},
			#	},
			#},
			# BSC JAMMER (2026-12-22): see BscJammer.
			{
				'name': 'BSC Jammer ON/OFF',
				'function': 'BscJammer',
				'vars': {
					'action': {
						'label': 'Jammer',
						'options': {
							'on': 'ON (XMIT)',
							'off': 'OFF',
							'leave': 'Change settings only',
						},
					},
					'power': {'label': 'Power', 'options': {'leave': 'Leave as is', 'low': 'LOW', 'norm': 'NORM', 'high': 'HIGH'}},
					'targets': {'label': 'Max Targets', 'options': {'leave': 'Leave as is', '2': '2', '4': '4', '6': '6', '9': '9', '12': '12'}},
					'direction': {'label': 'Direction', 'options': {'leave': 'Leave as is', 'auto': 'AUTO', 'forward': 'FORWARD', 'left': 'LEFT', 'right': 'RIGHT', 'aft': 'AFT'}},
					# Which key EWS Jammer is on under F10 Other: it moves when the server shows more or fewer menus above it.
					'ewsKey': {'label': 'EWS Jammer is on', 'options': {'7': 'F7', '6': 'F6', '8': 'F8'}},
				},
			},
			# BSC CRATES (2026-12-22): see BscCrates.
			{
				'name': 'BSC Crates',
				'function': 'BscCrates',
				'vars': {
					'crate1': {'label': 'Crate', 'options': dict(BSC_CRATE_OPTIONS)},
					'count1': {'label': 'How many', 'options': dict(BSC_CRATE_COUNTS)},
					'crate2': {'label': '2nd crate', 'options': {'none': '(none)', **BSC_CRATE_OPTIONS}},
					'count2': {'label': 'How many of the 2nd', 'options': dict(BSC_CRATE_COUNTS)},
					'crate3': {'label': '3rd crate', 'options': {'none': '(none)', **BSC_CRATE_OPTIONS}},
					'count3': {'label': 'How many of the 3rd', 'options': dict(BSC_CRATE_COUNTS)},
				},
			},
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
def ColdStart(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3

	pushSeqCmd = helper.makePushSeqCmd(seq)

	pushSeqCmd(0, '', '', 'Running Cold Start sequence')

	# Oil Cooler Flap switches ... AUTO (rear overhead panel)
	pushSeqCmd(dt, 'MECH_INTERFACE.oil_flap_1_auto', 1)  # Engine 1 oil cooler flap ... AUTO
	pushSeqCmd(dt, 'MECH_INTERFACE.oil_flap_2_auto', 1)  # Engine 2 oil cooler flap ... AUTO
	pushSeqCmd(dt, 'MECH_INTERFACE.oil_flap_3_auto', 1)  # Engine 3 oil cooler flap ... AUTO
	pushSeqCmd(dt, 'MECH_INTERFACE.oil_flap_4_auto', 1)  # Engine 4 oil cooler flap ... AUTO

	# Generator switches 1-4 ... ON (forward overhead panel)
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.gen_1', 1)  # GEN 1 switch ... ON
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.gen_2', 1)  # GEN 2 switch ... ON
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.gen_3', 1)  # GEN 3 switch ... ON
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.gen_4', 1)  # GEN 4 switch ... ON

	# Battery switch ... ON
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.battery', 1)  # BTRY switch ... ON
	# APU start switch ... RUN right after battery power (fork change).  Positive value steps: STOP -> RUN -> START.
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.apu_selector', 1) # STOP -> RUN

	# Wait 50 seconds for avionics to power up (APU will not start until then).
	pushSeqCmd(dt, 'scriptText', 'Waiting for avionics to power up (50 sec)...')
	pushSeqCmd(50, 'scriptText', 'Avionics should be powered up now.')

	# Master Caution ... Reset
	pushSeqCmd(dt, 'PILOT_REF_MODE_PANEL.master_caution', 1)  # press
	pushSeqCmd(dt, 'PILOT_REF_MODE_PANEL.master_caution', 0)  # release

	# APU start: hold START for 5 sec, then release to RUN
	# ENGINE_APU_CTRL.apu_selector: positive value steps: STOP -> RUN -> START; negative value steps: START -> RUN -> STOP
	# ENGINE_APU_CTRL.apu_select_stop: 1 = STOP, 0 = RUN
	# The switch is already at RUN (set right after battery on), so one step reaches START.
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.apu_selector', 1) # APU start switch ... RUN -> START
	pushSeqCmd(5, 'ENGINE_APU_CTRL.apu_selector', -1) # Release to RUN, positive value steps: STOP -> RUN -> START; negative value steps: START -> RUN -> STOP
	pushSeqCmd(dt, 'scriptText', 'APU starting. Waiting 30 sec for 100% RPM...')
	pushSeqCmd(30, 'scriptText', 'APU should be at 100% RPM.')

	# External Power/APU switch ... APU
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.ext_elec', 2)  # 0 = EXT PWR, 1 = OFF, 2 = APU

	# NOTE: GPS acquisition starts when aircraft is on APU power.  Takes 1 minute, but we don't need a timer, because it'll have acquired by the time the engines are started.

	# Wait 8 seconds for the remaining avionics to power up.
	pushSeqCmd(dt, 'scriptText', 'Waiting for remaining avionics to power up (8 sec)...')
	pushSeqCmd(8, 'scriptText', 'Remaining avionics should be powered up now.')

	# Reset Electronic Circuit Breakers (if selected)
	if vars['electronicCircuitBreakers'] == 'reset':
		pushSeqCmd(dt, 'scriptSpeech', 'Resetting Electronic Circuit Breakers.')
		# Press CNBP ECB Key to open ECB page
		pushSeqCmd(dt, 'CNBP.cmd_3023', 1)  # ECB key ... press
		pushSeqCmd(dt, 'CNBP.cmd_3023', 0)  # release
		# Type 2 then press LSK L1 (HDD) to display ECBs on HDD 2
		pushSeqCmd(dt, 'CNBP.cmd_3003', 1)  # 2 key ... press
		pushSeqCmd(dt, 'CNBP.cmd_3003', 0)  # release
		pushSeqCmd(dt, 'CNBP.cmd_3013', 1)  # LSK L1 (HDD) ... press
		pushSeqCmd(dt, 'CNBP.cmd_3013', 0)  # release
		# Enter ECB circuit numbers: 481 482 483 902 108 109 609 613.  Typed at our legacy speed (fork change): 0.1 s press, 0.1 s release.
		# CNBP number keys: 0 = cmd_3001, 1 = cmd_3002 ... 9 = cmd_3010.
		for digit in '481482483902108109609613':
			pushSeqCmd(0.1, f'CNBP.cmd_{3001 + int(digit)}', 1, f'ECB digit {digit}')
			pushSeqCmd(0.1, f'CNBP.cmd_{3001 + int(digit)}', 0)
		# Press LSK R1 (RESET) twice to reset and confirm
		pushSeqCmd(dt, 'CNBP.cmd_3017', 1)  # LSK R1 (RESET) ... press
		pushSeqCmd(dt, 'CNBP.cmd_3017', 0)  # release
		pushSeqCmd(dt, 'CNBP.cmd_3017', 1)  # Confirm ... press
		pushSeqCmd(dt, 'CNBP.cmd_3017', 0)  # release
		# Press LSK L1 again to turn off ECB page and restore HDD
		pushSeqCmd(dt, 'CNBP.cmd_3013', 1)  # LSK L1 (HDD/OFF) ... press
		pushSeqCmd(dt, 'CNBP.cmd_3013', 0)  # release

	# APU Bleed Air ... OPEN
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.bleed_apu', 1) # Press
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.bleed_apu', 0) # Release

	# ELEV TRIM TAB switch ... NORM
	pushSeqCmd(dt, 'MECH_INTERFACE.elev_trim', 2)  # 0 = EMER, 1 = OFF, 2 = NORM

	# Master Avionics - ON
	pushSeqCmd(dt, 'P_CNI.SELECT_10', 1) # MSTR AV ON
	pushSeqCmd(dt, 'P_CNI.SELECT_10', 0) # Release

	# Pilot Oxygen Diluter Lever ... NORMAL OXYGEN
	pushSeqCmd(dt, 'PLANE_ATM.cmd_3029', 0) # NORMAL OXYGEN
	# Copilot Oxygen Diluter Lever ... NORMAL OXYGEN
	pushSeqCmd(dt, 'PLANE_ATM.cmd_3034', 0) # NORMAL OXYGEN # NOTE The label for this is swapped with the 'Copilot Oxygen Supply Lever'.  This appears to be a bug.

	# Turn on and set up HUD for pilot and copilot.
	# Pilot HUD
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3023', 1) # Pilot HUD latch ... deploy (down)
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3025', 1) # Pilot HUD BRT knob ... pull ON
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3027', 1) # Pilot HUD NAV mode ... ON
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3027', 0) # release
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3028', 1) # Pilot HUD TACT mode ... ON
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3028', 0) # release
	# Pilot HUD UNCG is left off (fork change): no velocity vector uncage.
	# Copilot HUD
	pushSeqCmd(dt, 'C_DISPLAYS.cmd_3023', 1) # Copilot HUD latch ... deploy (down)
	pushSeqCmd(dt, 'C_DISPLAYS.cmd_3025', 1) # Copilot HUD BRT knob ... pull ON
	pushSeqCmd(dt, 'C_DISPLAYS.cmd_3027', 1) # Copilot HUD NAV mode ... ON
	pushSeqCmd(dt, 'C_DISPLAYS.cmd_3027', 0) # release
	pushSeqCmd(dt, 'C_DISPLAYS.cmd_3028', 1) # Copilot HUD TACT mode ... ON
	pushSeqCmd(dt, 'C_DISPLAYS.cmd_3028', 0) # release
	pushSeqCmd(dt, 'C_DISPLAYS.cmd_3029', 1) # Copilot HUD UNCG ... uncage velocity vector
	pushSeqCmd(dt, 'C_DISPLAYS.cmd_3029', 0) # release

	# Pressurization Mode knob ... AUTO
	pushSeqCmd(dt, 'PLANE_ATM.cmd_3012', 2) # 0 = CONST ALT, 1 = MAN, 2 = AUTO, 3 = NO PRESS, 4 = AUX VENT
	pushSeqCmd(dt, 'PLANE_ATM.cmd_3014', 1) # Pressurization Rate Control knob (AUTO RATE) ... fully up to MAX

	# Air Conditioning POWER buttons ... ON (forward overhead panel)
	pushSeqCmd(dt, 'PLANE_ATM.cmd_3001', 1) # Flight Station A/C Power ... ON
	pushSeqCmd(dt, 'PLANE_ATM.cmd_3001', 0) # Release
	pushSeqCmd(dt, 'PLANE_ATM.cmd_3002', 1) # Cargo Compartment A/C Power ... ON
	pushSeqCmd(dt, 'PLANE_ATM.cmd_3002', 0) # Release

	# Hydraulic system
	pushSeqCmd(dt, 'HYDRAULICS.aux_pump', 1) # AUX PUMP switch ... ON
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.anti_skid', 1) # ANTI-SKID switch ... ON
	pushSeqCmd(dt, 'HYDRAULICS.suction_boost_pump_boost', 1) # SUCTION BOOST PUMP switch ... ON
	pushSeqCmd(dt, 'HYDRAULICS.suction_boost_pump_boost', 0) # Release
	pushSeqCmd(dt, 'HYDRAULICS.suction_boost_pump_util', 1) # UTILITY SUCTION BOOST PUMP switch ... ON
	pushSeqCmd(dt, 'HYDRAULICS.suction_boost_pump_util', 0) # Release

	# Exterior lighting (forward overhead panel left) (fork change, from our legacy script).
	# Positions per the module's own keybind labels: strobes 0 = WHITE, 1 = OFF, 2 = RED (our old DCS BIOS script sent 0.0 here, which is OFF).
	pushSeqCmd(dt, 'LIGHTING_PANELS.ext_master', 0) # Exterior Lighting Master switch ... NORM, 0 = NORM, 1 = OVERRIDE
	pushSeqCmd(dt, 'LIGHTING_PANELS.ext_nav', 0) # Navigation Light Mode switch ... STEADY, 0 = STEADY, 1 = OFF, 2 = FLASH
	if vars['time'] == 'night':
		pushSeqCmd(dt, 'LIGHTING_PANELS.ext_strobe_top', 2) # Top Strobe Light switch ... RED, 0 = WHITE, 1 = OFF, 2 = RED
		pushSeqCmd(dt, 'LIGHTING_PANELS.ext_strobe_btm', 2) # Bottom Strobe Light switch ... RED, 0 = WHITE, 1 = OFF, 2 = RED
		pushSeqCmd(dt, 'LIGHTING_PANELS.ext_dim', 1) # Navigation Light Brightness switch ... BRIGHT
		pushSeqCmd(dt, 'LIGHTING_PANELS.ext_ledge', 1) # Leading Edge Light switch ... ON
		pushSeqCmd(dt, 'LIGHTING_PANELS.landing_left_position', 2) # Left Landing Light Motor switch ... EXTEND, 0 = RETRACT, 1 = HOLD, 2 = EXTEND
		pushSeqCmd(dt, 'LIGHTING_PANELS.landing_right_position', 2) # Right Landing Light Motor switch ... EXTEND
		pushSeqCmd(dt, 'LIGHTING_PANELS.landing_left', 1) # Left Landing Light switch ... ON
		pushSeqCmd(dt, 'LIGHTING_PANELS.landing_right', 1) # Right Landing Light switch ... ON
		pushSeqCmd(dt, 'LIGHTING_PANELS.taxi_light_wheels', 1) # Taxi Lights switch ... ON
		pushSeqCmd(dt, 'LIGHTING_PANELS.taxi_light_wings', 1) # Wingtip Taxi Lights switch ... ON
	else:
		pushSeqCmd(dt, 'LIGHTING_PANELS.ext_strobe_top', 1) # Top Strobe Light switch ... OFF, 0 = WHITE, 1 = OFF, 2 = RED
		pushSeqCmd(dt, 'LIGHTING_PANELS.ext_strobe_btm', 1) # Bottom Strobe Light switch ... OFF, 0 = WHITE, 1 = OFF, 2 = RED
		pushSeqCmd(dt, 'LIGHTING_PANELS.ext_dim', 0) # Navigation Light Brightness switch ... DIM
		pushSeqCmd(dt, 'LIGHTING_PANELS.ext_ledge', 0) # Leading Edge Light switch ... OFF
		pushSeqCmd(dt, 'LIGHTING_PANELS.landing_left_position', 0) # Left Landing Light Motor switch ... RETRACT
		pushSeqCmd(dt, 'LIGHTING_PANELS.landing_right_position', 0) # Right Landing Light Motor switch ... RETRACT
		pushSeqCmd(dt, 'LIGHTING_PANELS.landing_left', 0) # Left Landing Light switch ... OFF
		pushSeqCmd(dt, 'LIGHTING_PANELS.landing_right', 0) # Right Landing Light switch ... OFF
		pushSeqCmd(dt, 'LIGHTING_PANELS.taxi_light_wheels', 0) # Taxi Lights switch ... OFF
		pushSeqCmd(dt, 'LIGHTING_PANELS.taxi_light_wings', 0) # Wingtip Taxi Lights switch ... OFF
		pushSeqCmd(dt, 'LIGHTING_PANELS.covert_form_brt', 1) # Covert/Formation Light Brightness ... MAX

	# Interior lighting
	if vars['time'] == 'night':
		pushSeqCmd(dt, 'LIGHTING_PANELS.pilot_side_panel', 0.5) # Pilot Panel Backlighting ... 50%
		pushSeqCmd(dt, 'LIGHTING_PANELS.pilot_side_flood', 0.3) # Pilot Panel Flood Lighting ... 30%
		pushSeqCmd(dt, 'LIGHTING_PANELS.copilot_side_panel', 0.5) # Copilot Panel Backlighting ... 50%
		pushSeqCmd(dt, 'LIGHTING_PANELS.copilot_side_flood', 0.3) # Copilot Panel Flood Lighting ... 30%
		pushSeqCmd(dt, 'LIGHTING_PANELS.cp_ctrl_cnsl', 0.5) # Center Console Backlighting ... 50%
		pushSeqCmd(dt, 'LIGHTING_PANELS.overhead', 0.5) # Overhead Panel Backlighting ... 50%

	# Backup ADI ... Uncage
	pushSeqCmd(dt, 'MECH_INTERFACE.pitch_bar', 0.25) # Move pitch bar down.
	pushSeqCmd(dt, 'MECH_INTERFACE.pitch_bar', 0.51) # Move pitch bar back up to uncage.  NOTE If you do it to 0.50 exactly, it will not uncage, it must be slightly more or less than 0.50.
	pushSeqCmd(dt, 'MECH_INTERFACE.pitch_bar', 0.5) # Move pitch bar to center.

	# Anti-Icing systems (ICE PROTECTION panel, rear overhead panel left)
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.ice_prop_1', 1) # Propeller 1 Ice Protection switch ... AUTO, 0 = ON, 1 = AUTO, 2 = OFF
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.ice_prop_2', 1) # Propeller 2 Ice Protection switch ... AUTO, 0 = ON, 1 = AUTO, 2 = OFF
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.ice_prop_3', 1) # Propeller 3 Ice Protection switch ... AUTO, 0 = ON, 1 = AUTO, 2 = OFF
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.ice_prop_4', 1) # Propeller 4 Ice Protection switch ... AUTO, 0 = ON, 1 = AUTO, 2 = OFF
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.ice_pitot_c', 0) # Pilot Pitot Heat switch ... ON, 0 = ON, 1 = OFF
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.ice_pitot_cp', 0) # Copilot Pitot Heat switch ... ON, 0 = ON, 1 = OFF
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.ice_nesa_ctr', 0) # Center NESA Heat switch ... ON, 0 = ON, 1 = OFF
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.ice_nesa_side', 0) # Side/Lower NESA Heat switch ... ON, 0 = ON, 1 = OFF

	# RADAR MASTER knob ... ON
	pushSeqCmd(dt, 'NAV_RADAR.master_mode', 1) # 0 = OFF, 1 = ON, 2 = TEST

	# Set throttles to GND IDLE and keep them there through engine startup (no physical throttle input needed).
	pushSeqCmd(dt, 'scriptSimCommand', 'iCommandPlaneThrustCommon', 'Throttles to GND IDLE', value=0.678, hold=True)

	# Start all four engines together (fork change, as in our legacy script; DCS doesn't enforce the 3-4-2-1 order).
	# ENGINE_APU_CTRL.engine_N_start_select: positive value steps: MOTOR -> STOP -> RUN -> START; negative value steps: START -> RUN -> STOP -> MOTOR
	pushSeqCmd(dt, 'scriptSpeech', 'Starting all engines.')
	for engine in (1, 2, 3, 4):
		pushSeqCmd(dt, f'ENGINE_APU_CTRL.engine_{engine}_start_select', 1) # STOP -> RUN
		pushSeqCmd(dt, f'ENGINE_APU_CTRL.engine_{engine}_start_select', 1) # RUN -> START
	# Hold START for 5 sec, then release each to RUN.
	pushSeqCmd(5, 'ENGINE_APU_CTRL.engine_1_start_select', -1) # Release to RUN
	for engine in (2, 3, 4):
		pushSeqCmd(dt, f'ENGINE_APU_CTRL.engine_{engine}_start_select', -1) # Release to RUN
	pushSeqCmd(dt, 'scriptText', 'Engines starting. Waiting 45 sec for ground idle...')
	# Let go of the throttle hold once the engines are at ground idle (fork change: no announcement).  The throttles stay at GND IDLE until the physical throttle moves.
	pushSeqCmd(45, 'scriptSimCommand', 'iCommandPlaneThrustCommon', release=True)

	# GPS acquisition takes 1 minute from when aircraft goes onto APU power.  By the time we get here (after engine start), it should have acquired.
	pushSeqCmd(dt, 'P_CNI.INDEX', 1) # INDX button
	pushSeqCmd(dt, 'P_CNI.INDEX', 0) # Release
	pushSeqCmd(dt, 'P_CNI.SELECT_1', 1) # POWER UP
	pushSeqCmd(dt, 'P_CNI.SELECT_1', 0) # Release
	pushSeqCmd(dt, 'P_CNI.SELECT_11', 1) # AUTONAV
	pushSeqCmd(dt, 'P_CNI.SELECT_11', 0) # Release

	# Defensive systems (fork change, from our legacy script).
	# Pilot CNI navigation re-anchors on MC INDX -> MSN CMPTR INDEX -> R1 (DEF SYS CTRL) before every sub-page, so a dropped press can't land on the wrong page.
	# That matters: on DEF SYS CTRL, L4/L5 are the MWS/IRCM power toggles, so a mis-landed press would power one OFF.
	def cni(key, msg, settle=1.0):
		pushSeqCmd(settle, f'P_CNI.{key}', 1, msg)
		pushSeqCmd(0.3, f'P_CNI.{key}', 0)

	def defSysCtrl(settle):
		cni('MC_INDX', 'MC INDX ... MSN CMPTR INDEX', settle)
		cni('SELECT_7', 'R1 ... DEF SYS CTRL')

	defSysCtrl(dt)
	# MSTR PWR powers MWS, IRCM and the rest.  Don't press L4 (MWS PWR) or L5 (IRCM PWR) afterwards: they'd toggle back OFF.
	cni('SELECT_1', 'DEF SYS CTRL L1 ... MSTR PWR ON')
	pushSeqCmd(2.0, '', '', 'Wait for MSTR PWR to power the defensive systems')
	# CMDS page: OTHER1 ARM, OTHER2 ARM, JMR INTF ON (defaults are SAFE, SAFE, OFF, so one press each).
	defSysCtrl(dt)
	cni('SELECT_3', 'DEF SYS CTRL L3 ... CMDS')
	cni('SELECT_3', 'CMDS L3 ... OTHER1 ARM')
	cni('SELECT_4', 'CMDS L4 ... OTHER2 ARM', 0.5)
	cni('SELECT_5', 'CMDS L5 ... JMR INTF ON', 0.5)
	# RWR page: SHOW UNK on, then the audio and missile launch tests.
	defSysCtrl(0.5)
	cni('SELECT_2', 'DEF SYS CTRL L2 ... RWR')
	cni('SELECT_8', 'RWR R2 ... SHOW UNK ON')
	cni('SELECT_9', 'RWR R3 ... FTI ENABLE', 0.8)
	cni('SELECT_10', 'RWR R4 ... AUDIO TEST', 0.8)
	cni('SELECT_11', 'RWR R5 ... MSL LAUNCH TEST', 0.8)
	cni('MC_INDX', 'MC INDX ... back out', 0.5)

	# DEFENSIVE SYSTEMS panel
	pushSeqCmd(dt, 'CMS_MGR.emerg_jett_cover', 0) # CMS Jettison switch guard ... closed
	pushSeqCmd(dt, 'CMS_MGR.emerg_jett', 0) # CMS Jettison switch ... OFF
	pushSeqCmd(dt, 'CMS_MGR.arm_toggle_cms', 1) # DEFENSIVE SYSTEMS MASTER switch ... OPR, 0 = STBY, 1 = OPR
	pushSeqCmd(dt, 'CMS_MGR.mws_arm', 1) # ECM switch ... OPR, 0 = STBY, 1 = OPR
	pushSeqCmd(dt, 'CMS_MGR.ircm_toggle', 1) # IRCM switch ... OPR, 0 = STBY, 1 = OPR
	pushSeqCmd(dt, 'CMS_MGR.cms_profile_mode', 3) # CMDS knob ... AUTO, 0 = OFF, 1 = MAN, 2 = SEMI, 3 = AUTO, 4 = BYP
	pushSeqCmd(dt, 'CMS_MGR.rwr_sep', 1) # RWR TGT SEP ... press
	pushSeqCmd(dt, 'CMS_MGR.rwr_sep', 0) # release
	pushSeqCmd(dt, 'CMS_MGR.rwr_search', 1) # RWR SRCH ... press
	pushSeqCmd(dt, 'CMS_MGR.rwr_search', 0) # release

	# Pilot RWR volume knob ... pull to monitor, then 50%
	pushSeqCmd(dt, 'VOLUME_MANAGER.rwr_pull', 1) # Pull to monitor
	pushSeqCmd(dt, 'VOLUME_MANAGER.rwr', 0.5) # 50%

	# Computer Drop switch ... AD-MAN/TJ-AUTO (middle)
	pushSeqCmd(dt, 'MECH_INTERFACE.computer_drop', 1) # 0, 1 = AD-MAN/TJ-AUTO (middle), 2

	# ARC-210 radio ... TR+G, squelch ON (fork change, from our legacy script)
	pushSeqCmd(dt, 'VOLUME_MANAGER.arc_op_mode', 1) # 0 = OFF, 1 = TR+G, 2 = TR, 3 = ADF, 4 = CHG PRST, 5 = TEST, 6 = ZERO (PULL)
	pushSeqCmd(dt, 'VOLUME_MANAGER.arc_sql', 1) # Squelch switch ... ON

	# CNI-MU and AMU displays (fork change, from our legacy script).
	# Pilot CNI back to POWER UP (its AUTONAV and MSTR AV ON were selected above; pressing them again would toggle them off).
	pushSeqCmd(dt, 'P_CNI.INDEX', 1) # INDX button
	pushSeqCmd(0.3, 'P_CNI.INDEX', 0) # Release
	pushSeqCmd(0.5, 'P_CNI.SELECT_1', 1) # L1 ... POWER UP
	pushSeqCmd(0.3, 'P_CNI.SELECT_1', 0) # Release
	# Copilot CNI ... POWER UP, then AUTONAV (R5) and MSTR AV ON (R4).
	pushSeqCmd(0.5, 'C_CNI.INDEX', 1) # INDX button
	pushSeqCmd(0.3, 'C_CNI.INDEX', 0) # Release
	pushSeqCmd(0.5, 'C_CNI.SELECT_1', 1) # L1 ... POWER UP
	pushSeqCmd(0.3, 'C_CNI.SELECT_1', 0) # Release
	pushSeqCmd(0.5, 'C_CNI.SELECT_11', 1) # R5 ... AUTONAV
	pushSeqCmd(0.3, 'C_CNI.SELECT_11', 0) # Release
	pushSeqCmd(0.5, 'C_CNI.SELECT_10', 1) # R4 ... MSTR AV ON
	pushSeqCmd(0.3, 'C_CNI.SELECT_10', 0) # Release

	# Pilot AMU display layout.  The pilot AMU has two screens, and MAIN MENU spans both:
	#   LEFT screen:  <PFD <ENGINE <CAPS | NAV-RADAR> (R1)  SYS STATUS> (R2)  DIG MAP> (R3)  TAWS> (R4)
	#   RIGHT screen: <NAV SELECT <ACAWS <DIAGNOSTICS <PREFLIGHT | DEFAULTS> (R1)  -- (R2)  LIGHTING> (R3)  GCAS/TAWS AND STALL> (R4)
	# A page renders on the screen it was picked from, and its sub-pages (HDD POS, RANGE, OVERLAYS) on the other one.
	#   Display page (left): R1 = RANGE>, R2 = OVERLAYS>, R3 = HDD POS>, R4 = MAIN MENU>.  HDD POS (right): L1-L4 = HDD 1-4.
	#   RANGE (right): R2 = 40, R3 = 80.  OVERLAYS (right): R2 = RWR.  GCAS/TAWS (left): L1 = NORMAL/TACTICAL, R1 = POPUP INHIBIT, R2 = TERR INHIBIT, R4 = MAIN MENU>.
	amuKeys = {
		'R_L1': 'cmd_3001', 'R_L2': 'cmd_3002', 'R_L3': 'cmd_3003', 'R_L4': 'cmd_3004',
		'R_R1': 'cmd_3005', 'R_R2': 'cmd_3006', 'R_R3': 'cmd_3007', 'R_R4': 'cmd_3008',
		'L_L1': 'cmd_3011', 'L_L2': 'cmd_3012', 'L_L3': 'cmd_3013', 'L_L4': 'cmd_3014',
		'L_R1': 'cmd_3015', 'L_R2': 'cmd_3016', 'L_R3': 'cmd_3017', 'L_R4': 'cmd_3018',
	}

	def amu(key, msg):
		pushSeqCmd(0.6, f'P_DISPLAYS.{amuKeys[key]}', 1, msg)
		pushSeqCmd(0.15, f'P_DISPLAYS.{amuKeys[key]}', 0)

	pushSeqCmd(1.0, 'scriptSpeech', 'Configuring pilot displays.')
	# TAWS ... HDD 2, range 40, RWR overlay
	amu('L_R4', 'MAIN MENU ... TAWS>')
	amu('R_L2', 'HDD POS ... HDD 2')
	amu('L_R1', 'TAWS ... RANGE>')
	amu('R_R2', 'RANGE ... 40')
	amu('L_R2', 'TAWS ... OVERLAYS>')
	amu('R_R2', 'OVERLAYS ... RWR')
	amu('L_R4', 'TAWS ... MAIN MENU>')
	# DIG MAP ... HDD 3
	amu('L_R3', 'MAIN MENU ... DIG MAP>')
	amu('R_L3', 'HDD POS ... HDD 3')
	amu('L_R4', 'DIG MAP ... MAIN MENU>')
	# NAV-RADAR ... HDD 1, range 80, RWR overlay
	amu('L_R1', 'MAIN MENU ... NAV-RADAR>')
	amu('R_L1', 'HDD POS ... HDD 1')
	amu('L_R1', 'NAV-RADAR ... RANGE>')
	amu('R_R3', 'RANGE ... 80')
	amu('L_R2', 'NAV-RADAR ... OVERLAYS>')
	amu('R_R2', 'OVERLAYS ... RWR')
	amu('L_R4', 'NAV-RADAR ... MAIN MENU>')
	# GCAS/TAWS: TACTICAL, POPUP INHIBIT, TERR INHIBIT (picked from the right screen, opens on the left)
	amu('R_R4', 'MAIN MENU ... GCAS/TAWS AND STALL>')
	amu('L_L1', 'GCAS/TAWS ... TACTICAL')
	amu('L_R1', 'GCAS/TAWS ... POPUP INHIBIT')
	amu('L_R2', 'GCAS/TAWS ... TERR INHIBIT')
	amu('L_R4', 'GCAS/TAWS ... MAIN MENU>')

	if vars['apu'] == 'turnOff':
		# APU shutdown
		pushSeqCmd(dt, 'ENGINE_APU_CTRL.ext_elec', 1) # External Power/APU switch ... OFF, 0 = EXT PWR, 1 = OFF, 2 = APU
		pushSeqCmd(dt, 'ENGINE_APU_CTRL.apu_selector', -1) # APU start switch ... RUN -> STOP

	pushHorsepowerReference(pushSeqCmd, dt)
	pushExternalTankTransfer(pushSeqCmd, dt, vars)

	# Parking brake is left set.
	pushSeqCmd(dt, 'MECH_INTERFACE.flap_axis', 0.5) # Flap Control Lever ... 50 percent (0 = up, 1 = 100 percent)
	pushSeqCmd(dt, 'scriptSpeech', 'Startup complete. Hold brakes and release parking brake when ready to taxi.')

	return seq


# Fork addition: external wing tanks feeding the main tanks, as an option on Cold Start and Hot Start.
# The transfer selectors have three positions.  Position 1 is OFF (recorded from a cold aircraft, see COLD_COCKPIT below).  The manual (Fuel Control
# Panel, item 6) gives the other two as FROM (pump sends the tank's fuel to the wing manifold) and TO (the tank takes fuel from the manifold), but
# neither the manual nor the module's files say which end of the switch is which, so the two numbers below are still to be confirmed in the cockpit:
# with the option run, the arrows on the two outer (external tank) switches must point away from their tanks and the four main tank arrows into theirs.
# If they are the other way round, swap the two numbers.
FUEL_TRANSFER_FROM = 0
FUEL_TRANSFER_TO = 2

# Fork addition: horsepower reference bug to 5000 once the engines are running (Cold Start and Hot Start).
# Reference Select Switch positions, left to right on the panel: HP, RAD ALT, IAS, FPA, MINS.  IAS is position 2 (read from the game with the switch
# on IAS, and it is where a cold aircraft has it); HP as position 0 follows from the panel order and is still to be confirmed in the cockpit.
REF_SELECT_HP = 0
REF_SELECT_IAS = 2
# The REF SET knob is a free-turning knob: each command is one turn step to the right.  The horsepower reference moves in steps of 50 and stops at 5000,
# so sending more steps than the 100 needed from zero does no harm.  Raise the count if it ever stops short of 5000.
REF_SET_STEPS_TO_MAX_HP = 120

def pushHorsepowerReference(pushSeqCmd, dt):
	"""Pilot REF panel: select HP, turn the REF SET knob right up to 5000, then put the selector back on IAS."""
	pushSeqCmd(dt, 'PILOT_REF_MODE_PANEL.ref_select', REF_SELECT_HP) # Pilot Reference Select Switch ... HP
	for _ in range(REF_SET_STEPS_TO_MAX_HP):
		pushSeqCmd(0.03, 'PILOT_REF_MODE_PANEL.ref_set', 1) # Pilot Reference Set Knob ... one step right
	pushSeqCmd(dt, 'PILOT_REF_MODE_PANEL.ref_select', REF_SELECT_IAS) # Pilot Reference Select Switch ... back to IAS


def pushExternalTankTransfer(pushSeqCmd, dt, vars):
	"""External tanks to FROM and main tanks to TO when the pilot asked for it; nothing otherwise.  Run it with the engines and generators on line."""
	if vars.get('externalTanks') != 'toMains':
		return
	for tank in (1, 2):
		pushSeqCmd(dt, f'FUEL_SYSTEM.transfer_ext_{tank}', FUEL_TRANSFER_FROM) # External tank transfer pump ... FROM
	for tank in (1, 2, 3, 4):
		pushSeqCmd(dt, f'FUEL_SYSTEM.transfer_main_{tank}', FUEL_TRANSFER_TO) # Main tank transfer selector ... TO (its fill valve opens)
	# The manual's corrective action for the L/R EXT TK EMPTY advisory is the transfer switch to OFF, and nothing here does that later.
	pushSeqCmd(dt, 'scriptSpeech', 'External tanks are feeding the main tanks. Set the transfer switches to off when the external tanks are empty.')


###############################################################################
###############################################################################
def HotStart(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3

	pushSeqCmd = helper.makePushSeqCmd(seq)

	pushSeqCmd(0, '', '', 'Running Hot Start sequence')

	pushSeqCmd(dt, 'PLANE_ATM.cmd_3014', 1) # Pressurization Rate Control knob (AUTO RATE) ... fully up to MAX

	# Defensive Systems
	pushSeqCmd(dt, 'CMS_MGR.mws_arm', 1)            # ECM switch ... OPR
	pushSeqCmd(dt, 'CMS_MGR.ircm_toggle', 1)        # IRCM switch ... OPR
	pushSeqCmd(dt, 'CMS_MGR.cms_profile_mode', 1) # 0 = OFF, 1 = MAN, 2 = SEMI, 3 = AUTO, 4 = BYP

	# Turn on and set up HUD for pilot and copilot.
	# Pilot HUD
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3029', 1) # Pilot HUD UNCG ... uncage velocity vector
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3029', 0) # release
	# Copilot HUD
	pushSeqCmd(dt, 'C_DISPLAYS.cmd_3029', 1) # Copilot HUD UNCG ... uncage velocity vector
	pushSeqCmd(dt, 'C_DISPLAYS.cmd_3029', 0) # release

	if vars['time'] == 'night':
		pushSeqCmd(dt, 'LIGHTING_PANELS.display_master', 0.5)
		pushSeqCmd(dt, 'LIGHTING_PANELS.copilot_display_master', 0.5)
		pushSeqCmd(dt, 'LIGHTING_PANELS.pilot_side_panel', 0.4)
		pushSeqCmd(dt, 'LIGHTING_PANELS.pilot_side_flood', 0.3)
		pushSeqCmd(dt, 'LIGHTING_PANELS.copilot_side_panel', 0.4)
		pushSeqCmd(dt, 'LIGHTING_PANELS.copilot_side_flood', 0.3)
		pushSeqCmd(dt, 'LIGHTING_PANELS.dome_light', 0.2)

	# Set GCAS to Tactical mode
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3008', 1) # GCAS/TAWS AND STALL
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3008', 0) # Release
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3011', 1) # NORMAL/TACTICAL (toggles)
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3011', 0) # Release
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3018', 1) # MAIN MENU
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3018', 0) # Release

	if vars['apu'] == 'turnOff':
		# APU shutdown
		pushSeqCmd(dt, 'ENGINE_APU_CTRL.ext_elec', 1) # External Power/APU switch ... OFF, 0 = EXT PWR, 1 = OFF, 2 = APU
		pushSeqCmd(dt, 'ENGINE_APU_CTRL.apu_selector', -1) # APU start switch ... RUN -> STOP

	pushSeqCmd(dt, 'MECH_INTERFACE.flap_axis', 0.5) # Flap Control Lever ... 50 percent (0 = up, 1 = 100 percent)
	pushHorsepowerReference(pushSeqCmd, dt)
	pushExternalTankTransfer(pushSeqCmd, dt, vars)

	return seq


###############################################################################
###############################################################################
def AirStart(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3

	pushSeqCmd = helper.makePushSeqCmd(seq)

	pushSeqCmd(0, '', '', 'Running Hot Start sequence')

	# Turn on and set up HUD for pilot and copilot.
	# Pilot HUD
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3029', 1) # Pilot HUD UNCG ... uncage velocity vector
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3029', 0) # release
	# Copilot HUD
	pushSeqCmd(dt, 'C_DISPLAYS.cmd_3029', 1) # Copilot HUD UNCG ... uncage velocity vector
	pushSeqCmd(dt, 'C_DISPLAYS.cmd_3029', 0) # release

	if vars['time'] == 'night':
		pushSeqCmd(dt, 'LIGHTING_PANELS.display_master', 0.5)
		pushSeqCmd(dt, 'LIGHTING_PANELS.copilot_display_master', 0.5)
		pushSeqCmd(dt, 'LIGHTING_PANELS.pilot_side_panel', 0.4)
		pushSeqCmd(dt, 'LIGHTING_PANELS.pilot_side_flood', 0.3)
		pushSeqCmd(dt, 'LIGHTING_PANELS.copilot_side_panel', 0.4)
		pushSeqCmd(dt, 'LIGHTING_PANELS.copilot_side_flood', 0.3)
		pushSeqCmd(dt, 'LIGHTING_PANELS.dome_light', 0.2)

	# Set GCAS to Tactical mode
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3008', 1) # GCAS/TAWS AND STALL
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3008', 0) # Release
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3011', 1) # NORMAL/TACTICAL (toggles)
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3011', 0) # Release
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3018', 1) # MAIN MENU
	pushSeqCmd(dt, 'P_DISPLAYS.cmd_3018', 0) # Release

	return seq


###############################################################################
###############################################################################
# Where the switches of the main panels sit in a cold aircraft, as a position index per control, by device.
# Recorded from a freshly spawned cold C-130J on 2026-12-07 (the whole recording is config/C-130J-cold-cockpit-snapshot.json).  Shutdown puts the cockpit back to these as its last step.
# Left out on purpose: fire handles, gear, parking brake, ramp and doors, airdrop and chute controls, emergency and jettison switches, trims, test switches, the CNI and display keys,
# the autopilot panel, the radio and intercom panel, and any control whose recorded value is not a clean position (the Pressurization Mode knob and the oxygen levers).
C130J_COLD_POSITIONS = {
	'CMS_MGR': {'arm_toggle_cms': 0, 'cms_profile_mode': 0, 'ircm_toggle': 0, 'man_prog': 2, 'mws_arm': 0, 'rwr_alt': 0, 'rwr_handoff': 0, 'rwr_search': 0, 'rwr_sep': 0, 'rwr_track': 0},
	'COPILOT_REF_MODE_PANEL': {'ref_select': 2},
	'ENGINE_APU_CTRL': {'anti_skid': 0, 'apu_alarm': 0, 'atcs': 0, 'atcs_guard': 0, 'battery': 0, 'bleed_apu': 0, 'bleed_eng_1': 1, 'bleed_eng_2': 1, 'bleed_eng_3': 1, 'bleed_eng_4': 1, 'de_ice': 0, 'divider': 1, 'ext_elec': 1, 'fadec_1': 1, 'fadec_2': 1, 'fadec_3': 1, 'fadec_4': 1, 'gen_1': 0, 'gen_2': 0, 'gen_3': 0, 'gen_4': 0, 'guard_1': 0, 'guard_2': 0, 'guard_3': 0, 'guard_4': 0, 'ice_engine': 1, 'ice_nesa_ctr': 1, 'ice_nesa_side': 1, 'ice_pitot_c': 1, 'ice_pitot_cp': 1, 'ice_prop_1': 2, 'ice_prop_2': 2, 'ice_prop_3': 2, 'ice_prop_4': 2, 'ice_wing': 1, 'iso_left': 1, 'iso_right': 1, 'prop_ctrl_1': 1, 'prop_ctrl_2': 1, 'prop_ctrl_3': 1, 'prop_ctrl_4': 1, 'prop_sync': 0, 'wipers': 1},
	'FUEL_SYSTEM': {'dump_guard_left': 0, 'dump_guard_right': 0, 'dump_left': 0, 'dump_right': 0, 'main_xfeed': 0, 'spr_valve': 1, 'tank_select': 0, 'transfer_aux_1': 1, 'transfer_aux_2': 1, 'transfer_ext_1': 1, 'transfer_ext_2': 1, 'transfer_main_1': 1, 'transfer_main_2': 1, 'transfer_main_3': 1, 'transfer_main_4': 1, 'xfeed_eng1': 0, 'xfeed_eng2': 0, 'xfeed_eng3': 0, 'xfeed_eng4': 0},
	'HYDRAULICS': {'ale_boost': 0, 'ale_boost_guard': 0, 'ale_util': 0, 'ale_util_guard': 0, 'aux_pump': 0, 'cargo_aux_pump_on': 0, 'elevator_boost': 0, 'elevator_boost_guard': 0, 'elevator_util': 0, 'elevator_util_guard': 0, 'hyd_boost_1': 0, 'hyd_boost_2': 0, 'hyd_util_1': 0, 'hyd_util_2': 0, 'rudder_boost': 0, 'rudder_boost_guard': 0, 'rudder_util': 0, 'rudder_util_guard': 0, 'suction_boost_pump_boost': 0, 'suction_boost_pump_util': 0},
	'LIGHTING_PANELS': {'ann_dim_brt': 1, 'ext_dim': 0, 'ext_ledge': 0, 'ext_master': 0, 'ext_nav': 1, 'ext_strobe_btm': 1, 'ext_strobe_top': 1, 'landing_left': 0, 'landing_left_position': 1, 'landing_right': 0, 'landing_right_position': 1, 'master_mode': 1, 'taxi_light_wheels': 0, 'taxi_light_wings': 0},
	'MECH_INTERFACE': {'air_defelector': 0, 'cni_pri_toggle': 0, 'computer_drop': 0, 'lsgi_1': 0, 'lsgi_2': 0, 'lsgi_3': 0, 'lsgi_4': 0},
	'NAV_RADAR': {'bcn_mode': 0, 'frz': 0, 'gain': 1, 'intensity': 1, 'intensity_mode': 0, 'map_mode': 0, 'master_mode': 0, 'msn_mode': 0, 'ofs': 0, 'pen': 0, 'prcn': 0, 'psel': 0, 'sctr': 0, 'sp_mode': 0, 'ws_mode': 0, 'wx_mode': 0},
	'PILOT_REF_MODE_PANEL': {'ref_select': 2},
	'PLANE_ATM': {'cmd_3001': 0, 'cmd_3002': 0, 'cmd_3003': 1, 'cmd_3004': 1, 'cmd_3005': 0, 'cmd_3006': 0, 'cmd_3007': 0, 'cmd_3008': 1, 'cmd_3009': 1, 'cmd_3010': 1, 'cmd_3030': 1, 'cmd_3033': 1},
}


def Shutdown(config, vars, helper, *args, **kwargs):
	seq = []
	# Every command here sets a switch straight to a position (no press/release pairs, no pages to wait for), so they can go out almost back to back.
	# The whole sequence takes about 3 seconds; raise dt if a switch ever gets missed.
	dt = 0.05

	pushSeqCmd = helper.makePushSeqCmd(seq)

	pushSeqCmd(0, '', '', 'Running Shutdown sequence')
	pushSeqCmd(0, 'scriptSpeech', 'Set power levers to ground idle position.')

	# Stop engines first, so they spool down while everything else is switched off.
	for engine in (1, 2, 3, 4):
		pushSeqCmd(dt, f'ENGINE_APU_CTRL.engine_{engine}_start_select', -1) # Engine start switch ... RUN -> STOP

	# Cage backup ADI: pull now, release at the end of the sequence (the knob is held the whole time at no cost).
	pushSeqCmd(dt, 'MECH_INTERFACE.pitch_bar_cage', 1) # Backup ADI cage knob ... pull (cage)

	# External Power/APU switch ... OFF, then APU ... STOP
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.ext_elec', 1) # EXT PWR/APU switch ... OFF
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.apu_selector', -1) # APU start switch ... STOP

	for control, value in (
		# Radar Master ... OFF
		('NAV_RADAR.master_mode', 0),
		# Anti-Icing ... OFF.  Propeller Ice Protection: 0 = ON, 1 = AUTO, 2 = OFF
		('ENGINE_APU_CTRL.ice_prop_1', 2),
		('ENGINE_APU_CTRL.ice_prop_2', 2),
		('ENGINE_APU_CTRL.ice_prop_3', 2),
		('ENGINE_APU_CTRL.ice_prop_4', 2),
		('ENGINE_APU_CTRL.ice_pitot_c', 1), # Pilot Pitot Heat ... OFF
		('ENGINE_APU_CTRL.ice_pitot_cp', 1), # Copilot Pitot Heat ... OFF
		('ENGINE_APU_CTRL.ice_nesa_ctr', 1), # Center NESA Heat ... OFF
		('ENGINE_APU_CTRL.ice_nesa_side', 1), # Side NESA Heat ... OFF
		# Defensive Systems ... OFF
		('CMS_MGR.arm_toggle_cms', 0), # CMS MASTER switch ... OFF
		('CMS_MGR.mws_arm', 0), # ECM switch ... OFF
		('CMS_MGR.ircm_toggle', 0), # IRCM switch ... OFF
		('CMS_MGR.cms_profile_mode', 0), # 0 = OFF, 1 = MAN, 2 = SEMI, 3 = AUTO, 4 = BYP
		# Stow HUDs
		('P_DISPLAYS.cmd_3025', 0), # Pilot HUD BRT knob ... push off
		('P_DISPLAYS.cmd_3023', 0), # Pilot HUD latch ... stow (up)
		('C_DISPLAYS.cmd_3025', 0), # Copilot HUD BRT knob ... push off
		('C_DISPLAYS.cmd_3023', 0), # Copilot HUD latch ... stow (up)
		# Hydraulics ... OFF
		('HYDRAULICS.suction_boost_pump_boost', 0), # SUCTION BOOST PUMP switch ... OFF
		('HYDRAULICS.suction_boost_pump_util', 0), # UTILITY SUCTION BOOST PUMP switch ... OFF
		('HYDRAULICS.aux_pump', 0), # AUX PUMP switch ... OFF
		('ENGINE_APU_CTRL.anti_skid', 0), # ANTI-SKID switch ... OFF
		# Exterior lights ... OFF
		('LIGHTING_PANELS.ext_strobe_top', 1), # Top Strobe Light switch ... OFF
		('LIGHTING_PANELS.ext_strobe_btm', 1), # Bottom Strobe Light switch ... OFF
		('LIGHTING_PANELS.ext_nav', 1), # Navigation Light Mode switch ... OFF
		('LIGHTING_PANELS.ext_master', 0), # Exterior Lighting Master switch ... NORM
		# Interior lights ... OFF
		('LIGHTING_PANELS.display_master', 0.1),
		('LIGHTING_PANELS.copilot_display_master', 0.1),
		('LIGHTING_PANELS.pilot_side_panel', 0.1),
		('LIGHTING_PANELS.pilot_side_flood', 0.1),
		('LIGHTING_PANELS.copilot_side_panel', 0.1),
		('LIGHTING_PANELS.copilot_side_flood', 0.1),
		('LIGHTING_PANELS.dome_light', 0.1),
		# Generator switches 1-4 ... OFF (forward overhead panel)
		('ENGINE_APU_CTRL.gen_1', 0),
		('ENGINE_APU_CTRL.gen_2', 0),
		('ENGINE_APU_CTRL.gen_3', 0),
		('ENGINE_APU_CTRL.gen_4', 0),
		# Oil Cooler Flap switches ... FIXED (rear overhead panel)
		('MECH_INTERFACE.oil_flap_1_fixed', 1),
		('MECH_INTERFACE.oil_flap_2_fixed', 1),
		('MECH_INTERFACE.oil_flap_3_fixed', 1),
		('MECH_INTERFACE.oil_flap_4_fixed', 1),
	):
		pushSeqCmd(dt, control, value)

	pushSeqCmd(dt, 'MECH_INTERFACE.pitch_bar_cage', 0) # Backup ADI cage knob ... release

	# Battery ... OFF
	pushSeqCmd(dt, 'ENGINE_APU_CTRL.battery', 0) # BTRY switch ... OFF

	# Last of all, the switches of the main panels back to where a cold aircraft has them (C130J_COLD_POSITIONS), so the next cold start begins from the same cockpit.
	for device, positions in C130J_COLD_POSITIONS.items():
		for control, position in positions.items():
			pushSeqCmd(0.03, f'{device}.{control}', position)

	pushSeqCmd(dt, 'scriptSpeech', 'Shutdown complete.')

	return seq


###############################################################################
###############################################################################
# CNI-MU keypad keys for the characters that can be typed into the scratchpad.  There is no plus key: numbers are positive unless preceded by minus.
CNI_SPECIAL_KEYS = {'.': 'KBD_DOT', '/': 'KBD_SLASH', ' ': 'KBD_SPACE', '-': 'KBD_PLUSMINUS'}

def cniKey(char):
	if char.isascii() and char.isalnum():
		return f'KBD_{char.upper()}'
	if char in CNI_SPECIAL_KEYS:
		return CNI_SPECIAL_KEYS[char]
	raise ValueError(f'The CNI-MU keypad has no key for {char!r}.  Use letters, digits, ".", "/", "-" and space.')


MODULE = 'C-130J-30'
CNI_ELEMENTS = 'custom.CNI_ELEMENTS' # Every text element of the pilot CNI page shown, as 'ordinal=value;' (config/customControls/C-130J-30.json).
NO_WAYPOINT = '(none)'

def cniElements(dump):
	"""{ordinal: text} of the pilot CNI page from a custom.CNI_ELEMENTS read; {} if the display couldn't be read."""
	elements = {}
	for chunk in (dump if isinstance(dump, str) else '').split(';'):
		ordinal, separator, value = chunk.partition('=')
		if separator and ordinal.strip().isdigit():
			elements[int(ordinal)] = value
	return elements


def legsPage(elements):
	"""(page, pageCount, [waypoint names, top row first]) of the ACT LEGS page shown, or None if the CNI shows anything else (LEGS HIST included).

	A waypoint row reads course, distance, ETA, name (e.g. '305^', '45NM', '----:--', '*LL01'), so a name is the element 3 after a course that is followed by a distance.
	"""
	values = [elements[ordinal] for ordinal in sorted(elements)]
	if not any('LEGS' in value and '<' not in value and 'HIST' not in value for value in values):
		return None
	pageOfPages = next((value for value in values if re.fullmatch(r'\d+/\d+', value)), None)
	if pageOfPages is None:
		return None
	page, pageCount = (int(number) for number in pageOfPages.split('/'))
	names = [
		elements[ordinal + 3] for ordinal in sorted(elements)
		if re.fullmatch(r'(\d{3}|---)\^T?', elements[ordinal]) and elements.get(ordinal + 1, '').endswith('NM') and elements.get(ordinal + 3)
	]
	return page, pageCount, names


class LegsWalk:
	"""Pages through ACT LEGS from its first page.  Press the CNI key in .key, pass the elements of the page it brings up to show(), and repeat until .key is None.

	.names collects every waypoint name seen.  With a wanted waypoint the walk stops on the page that lists it and .row is its row there (1-5); .row stays None if it isn't in the flight plan.
	"""

	def __init__(self, wanted=None):
		self.wanted = wanted
		self.key = 'LEGS'
		self.names = []
		self.row = None
		self._seenPages = set()

	def show(self, elements):
		self.key = None
		legs = legsPage(elements)
		if legs is None or legs[0] in self._seenPages:
			return
		page, pageCount, pageNames = legs
		self.names.extend(pageNames)
		if self.wanted in pageNames:
			self.row = pageNames.index(self.wanted) + 1
		elif page < pageCount:
			self._seenPages.add(page)
			self.key = 'NEXT'


def waypointDataPosition(elements, name):
	"""(latitude, longitude) in degrees from the named waypoint's WAYPOINT DATA page ('N68^59.392 E019^14.430'), or None if the CNI shows another page or waypoint."""
	values = list(elements.values())
	if name not in values or not any('WAYPOINT DATA' in value for value in values):
		return None
	for value in values:
		match = re.fullmatch(r'([NS])(\d{2})\^(\d{2}\.\d+) ([EW])(\d{3})\^(\d{2}\.\d+)', value)
		if match:
			latitude = (int(match[2]) + float(match[3]) / 60) * (1 if match[1] == 'N' else -1)
			longitude = (int(match[5]) + float(match[6]) / 60) * (1 if match[4] == 'E' else -1)
			return latitude, longitude
	return None


def trueCourse(fromPosition, toPosition):
	"""Initial great circle course in degrees true from one (latitude, longitude) to another."""
	fromLat, fromLon, toLat, toLon = (math.radians(value) for value in (*fromPosition, *toPosition))
	east = math.sin(toLon - fromLon) * math.cos(toLat)
	north = math.cos(fromLat) * math.sin(toLat) - math.sin(fromLat) * math.cos(toLat) * math.cos(toLon - fromLon)
	return math.degrees(math.atan2(east, north)) % 360


def magneticCourse(course, trueHeading, magneticHeading):
	"""A true course as a whole magnetic course (1-360), with the variation taken from the aircraft's own true and magnetic headings (radians, as DCS exports them)."""
	variation = math.degrees(trueHeading - magneticHeading)
	return round(course - variation - 1) % 360 + 1


def distanceNm(fromPosition, toPosition):
	"""Great circle distance in nautical miles between two (latitude, longitude) positions in degrees."""
	fromLat, fromLon, toLat, toLon = (math.radians(value) for value in (*fromPosition, *toPosition))
	a = math.sin((toLat - fromLat) / 2) ** 2 + math.cos(fromLat) * math.cos(toLat) * math.sin((toLon - fromLon) / 2) ** 2
	return 2 * 3440.065 * math.asin(math.sqrt(a))


# Distance from the target at which a MOAB released at each altitude reaches it, from the notes in the module's in-game MOAB DROP checklist:
# 20,000 ft 3.25 nmi; 10,000 ft 2.0 nmi (3.0 is too far); 5,000 ft 1.5 nmi (1.25 is too close).  The bomb only starts guiding 4,000 ft below the drop altitude.
MOAB_RELEASE_TABLE = ((5000, 1.5), (10000, 2.0), (20000, 3.25))

def moabReleaseDistance(altitudeFeet):
	"""How far from the target (nmi) to release a MOAB at this altitude: the checklist's three tested drops, joined by straight lines and held flat beyond them."""
	if altitudeFeet <= MOAB_RELEASE_TABLE[0][0]:
		return MOAB_RELEASE_TABLE[0][1]
	for (lowAltitude, lowDistance), (highAltitude, highDistance) in zip(MOAB_RELEASE_TABLE, MOAB_RELEASE_TABLE[1:]):
		if altitudeFeet <= highAltitude:
			return lowDistance + (highDistance - lowDistance) * (altitudeFeet - lowAltitude) / (highAltitude - lowAltitude)
	return MOAB_RELEASE_TABLE[-1][1]


class RunInTrack:
	"""Follows the aircraft's position over time relative to a point of impact.

	update() returns (distance in NM, closure in NM/sec, onCourse), or None while the sim is paused (model time not moving).
	closure is None on the first update; onCourse means the ground track points at the PI within ON_COURSE_DEGREES.
	"""

	ON_COURSE_DEGREES = 10

	def __init__(self, piPosition):
		self.piPosition = piPosition
		self._last = None # (position, distance, modelTime) of the previous update

	def update(self, position, modelTime):
		distance = distanceNm(position, self.piPosition)
		if self._last and modelTime <= self._last[2]:
			return None
		closure, onCourse = None, False
		if self._last:
			lastPosition, lastDistance, lastTime = self._last
			elapsed = modelTime - lastTime
			groundSpeed = distanceNm(lastPosition, position) / elapsed
			closure = (lastDistance - distance) / elapsed
			onCourse = groundSpeed > 0 and closure >= groundSpeed * math.cos(math.radians(self.ON_COURSE_DEGREES))
		self._last = (position, distance, modelTime)
		return distance, closure, onCourse


class MoabRelease:
	"""Decides when to open the ramp, press CAUTION and press JUMP on a MOAB run, from the aircraft's position over time.

	Feed update() the position (latitude, longitude), altitude in ft and DCS model time (sec).  It returns (actions, wait, status):
	actions to take now ('ramp' hold the RAMP/DOOR switch at OPEN, 'rampOff' let it go, 'caution', 'jump', 'tooClose'), how many seconds to wait before the next update, and a line saying where we are.
	Nothing is timed or released unless the aircraft is flying at the target (within ON_COURSE_DEGREES), so passing near it on the way to the run in does nothing.
	"""

	RAMP_LEAD = 150 # sec before release to start opening the ramp and door
	RAMP_HOLD = 40 # sec to hold the switch at OPEN (it springs back to OFF, which stops the ramp)
	CAUTION_LEAD = 60 # sec before release to press CAUTION ("1 min to drop point")
	LATE_NM = 0.25 # still release this far past the release point; any closer is too close for the bomb

	def __init__(self, piPosition):
		self.piPosition = piPosition
		self.done = False
		self.rampOpenedAt = None
		self.rampReleased = False
		self.cautioned = False
		self._track = RunInTrack(piPosition)
		self._tracked = False
		self._tooCloseSaid = False

	def update(self, position, altitudeFeet, modelTime):
		releaseDistance = moabReleaseDistance(altitudeFeet)
		tracked = self._track.update(position, modelTime)
		if tracked is None:
			return [], 1.0, f'{distanceNm(position, self.piPosition):.1f} NM from PI, release at {releaseDistance:.2f} NM (sim paused)'
		distance, closure, onCourse = tracked
		toGo = distance - releaseDistance
		status = f'{distance:.1f} NM from PI, release at {releaseDistance:.2f} NM'
		timeToGo = toGo / closure if onCourse else None
		firstUpdate, self._tracked = not self._tracked, True

		actions = []
		if self.rampOpenedAt is not None and not self.rampReleased and modelTime - self.rampOpenedAt >= self.RAMP_HOLD:
			actions.append('rampOff')
			self.rampReleased = True
		if timeToGo is not None:
			if toGo > 0:
				self._tooCloseSaid = False
			if toGo >= -self.LATE_NM:
				if self.rampOpenedAt is None and timeToGo <= self.RAMP_LEAD:
					actions.append('ramp')
					self.rampOpenedAt = modelTime
				if not self.cautioned and timeToGo <= self.CAUTION_LEAD:
					actions.append('caution')
					self.cautioned = True
				if toGo <= 0:
					actions.append('jump')
					self.done = True
			elif not self._tooCloseSaid:
				actions.append('tooClose')
				self._tooCloseSaid = True

		if timeToGo is not None and toGo > 0:
			status += f', {timeToGo:.0f} sec to go'
			pending = [timeToGo]
			if self.rampOpenedAt is None:
				pending.append(timeToGo - self.RAMP_LEAD)
			if not self.cautioned:
				pending.append(timeToGo - self.CAUTION_LEAD)
			wait = min(15.0, max(0.2, min(seconds for seconds in pending if seconds > 0) / 2))
		else:
			status += ', not flying at the PI' if timeToGo is None and not firstUpdate else ''
			wait = 2.0 if toGo < 5 else 10.0
		if self.rampOpenedAt is not None and not self.rampReleased:
			wait = min(wait, max(0.2, self.RAMP_HOLD - (modelTime - self.rampOpenedAt)))
		return actions, wait, status


def readCniWaypoints(cockpit):
	"""Every waypoint name on the pilot CNI's ACT LEGS pages, by paging through them; [] unless a C-130J is being flown."""
	if cockpit.aircraft() != MODULE:
		return []
	walk = LegsWalk()
	while walk.key:
		if not cockpit.press(f'{MODULE}/P_CNI.{walk.key}'):
			return []
		cockpit.wait(0.5)
		walk.show(cniElements(cockpit.read(f'{MODULE}/{CNI_ELEMENTS}')))
	return walk.names


# Dropdown options for MOAB Drop.  The two lists are built within moments of each other, so they share one pass through the LEGS pages.
def getCniWaypoints(cockpit):
	return cockpit.remembered('C-130J CNI waypoints', 5, lambda: readCniWaypoints(cockpit))

def getCniRunInWaypoints(cockpit):
	return [NO_WAYPOINT] + getCniWaypoints(cockpit)


SELECT_WAYPOINT = '(select)'

def isCarpPoint(name):
	"""True for the points a CARP adds to the flight plan around its PI (*TP turn point, *SD slowdown, *CARP release, *DZESC escape), which are not waypoints to drop on."""
	return bool(re.fullmatch(r'\*(TP|SD|CARP|DZ ?ESC)\d*', name or ''))


# PI choices for CARP Airdrop.  The list starts with a placeholder rather than a waypoint: when the waypoint chosen last time is no longer listed
# (a CARP in the flight plan changes what LEGS shows), the dropdown falls back to its first entry, and that must not silently become the drop point.
def getCarpPiWaypoints(cockpit):
	return [SELECT_WAYPOINT] + [name for name in getCniWaypoints(cockpit) if not isCarpPoint(name)]

def getCarpRunInWaypoints(cockpit):
	return [NO_WAYPOINT] + [name for name in getCniWaypoints(cockpit) if not isCarpPoint(name)]


class CniPilot:
	"""The pilot CNI-MU steps the airdrop scripts share: key presses, typing, reading the page shown, and finding flight plan waypoints.

	The methods that read are generators (use yield from): reading runs the commands queued so far, then looks at what they brought up.
	"""

	def __init__(self, pushSeqCmd, helper, fast=False):
		self.pushSeqCmd = pushSeqCmd
		self.helper = helper
		# Seconds before a key press, for the key held down, and for a page to draw before it is read.  The fast set is for CARP Airdrop, which has a lot to enter.
		self.settle, self.hold, self.drawTime = (0.1, 0.08, 0.2) if fast else (0.5, 0.3, 0.5)

	def press(self, key, msg, settle=None):
		self.pushSeqCmd(self.settle if settle is None else settle, f'P_CNI.{key}', 1, msg)
		self.pushSeqCmd(self.hold, f'P_CNI.{key}', 0)

	def typeKeys(self, text, keyTime):
		for key in [cniKey(char) for char in text]:
			self.pushSeqCmd(keyTime, f'P_CNI.{key}', 1)
			self.pushSeqCmd(keyTime, f'P_CNI.{key}', 0)

	def clearScratchpad(self):
		# Hold CLR for more than 3 sec to empty the scratchpad (a single press only removes one character or a message).
		self.pushSeqCmd(0.3, 'P_CNI.CLR', 1, 'CLR ... hold to clear scratchpad')
		self.pushSeqCmd(3.5, 'P_CNI.CLR', 0)

	def clearScratchpadIfNeeded(self):
		"""Empty the scratchpad, skipping the 3.5 sec CLR hold when the page shown ends in one of its own prompts (<PROGRESS, CARP PROG>): then nothing is in the scratchpad and no message is up.  A generator (use yield from)."""
		elements = yield from self.read(0.1)
		values = [elements[ordinal] for ordinal in sorted(elements)]
		if not values or not (values[-1].startswith('<') or values[-1].endswith('>')):
			self.clearScratchpad()

	def typeChecked(self, text, onMismatch=None):
		"""Type text into the scratchpad quickly and check it arrived whole; if it didn't, clear the scratchpad and type it again at the slower, proven pace.  A generator (use yield from).

		onMismatch(elements) is called with the page when the first try doesn't show the text, before retyping: the place to notice that something else was already in the scratchpad.
		"""
		for attempt, keyTime in enumerate((0.03, 0.1)):
			if attempt:
				self.clearScratchpad()
			self.pushSeqCmd(0, '', '', f'Typing {text}')
			self.typeKeys(text, keyTime)
			elements = yield from self.read(0.12)
			# The scratchpad is the last thing on the page, or the last but one when a CNI message follows it.
			if text in [elements[ordinal] for ordinal in sorted(elements)][-2:]:
				return
			if not attempt and onMismatch:
				onMismatch(elements)
		raise RuntimeError(f'The CNI scratchpad does not show {text!r} after typing it twice.')

	def typeIntoField(self, text, selectKey, fieldName):
		self.pushSeqCmd(0.5, '', '', f'Typing {text}')
		self.typeKeys(text, 0.1)
		self.press(selectKey, fieldName)

	def read(self, drawTime=None):
		self.pushSeqCmd(self.drawTime if drawTime is None else drawTime, '', '', 'Reading the CNI') # Give the page time to draw.
		yield # Run the key presses queued so far, then read what they brought up.
		return cniElements(self.helper.read(CNI_ELEMENTS, default=''))

	def showOnLegs(self, name, scriptName):
		"""Bring up the ACT LEGS page that lists the waypoint; returns its row (1-5)."""
		walk = LegsWalk(name)
		while walk.key:
			self.press(walk.key, f'{walk.key} ... looking for {name} on ACT LEGS')
			walk.show((yield from self.read()))
		if walk.row is None:
			raise RuntimeError(f'{name} is not on the pilot CNI ACT LEGS pages.  Select the {scriptName} script again to refresh the waypoint lists.')
		return walk.row

	def positionOf(self, name, scriptName):
		"""(latitude, longitude) of a flight plan waypoint, read from its WAYPOINT DATA page, which is left showing."""
		row = yield from self.showOnLegs(name, scriptName)
		self.press(f'SELECT_{6 + row}', f'LEGS R{row} ... WAYPOINT DATA for {name}')
		position = waypointDataPosition((yield from self.read()), name)
		if position is None:
			raise RuntimeError(f'Could not read the coordinates of {name} from its WAYPOINT DATA page.')
		return position

	def headings(self):
		"""The aircraft's (true, magnetic) headings in radians; their difference is the magnetic variation."""
		def heading(ref):
			value = self.helper.read(ref, default=None) # DCS now and then misses a telemetry query, so ask twice before giving up.
			return self.helper.read(ref) if value is None else value
		return heading('telemetry/LoGetSelfData.Heading'), heading('telemetry/LoGetMagneticYaw')

	def magneticRunIn(self, fromPosition, toPosition):
		"""The run in course between two positions as the CNI wants it: whole degrees magnetic, three digits.  Returns (magnetic text, true course)."""
		course = trueCourse(fromPosition, toPosition)
		return f'{magneticCourse(course, *self.headings()):03d}', course


def entryProblem(elements, lastLabel, text):
	"""Why an entry of text was not taken by the CNI page whose last fixed label is lastLabel (e.g. 'CARP PROG>'), or None if it was taken.

	Whatever follows that label is the scratchpad and then any CNI message.  A refused entry stays in the scratchpad with its reason after it ('224', 'NOT ALLOWED').
	A message alone is not a refusal: the CNI also posts advisories there (CARP XTRK, SLOWDOWN, END OF FLIGHT PLAN) while entries are going in.
	"""
	values = [elements[ordinal] for ordinal in sorted(elements)]
	if lastLabel not in values:
		return 'the page could not be read'
	trailing = values[len(values) - values[::-1].index(lastLabel):]
	return f'it shows {trailing[-1]!r}' if text in trailing else None


def chosenVar(vars, name):
	"""A script var as stripped text, with the dropdowns' '(none)' read as blank."""
	value = str(vars.get(name) or '').strip()
	return '' if value == NO_WAYPOINT else value


def flyRunIn(pushSeqCmd, helper, run, act):
	"""Feed a run in (MoabRelease) the aircraft's position until it is done, waiting as long as it asks between looks.  act(actions, status) queues the commands for what it decides.  A generator: use yield from."""
	wait, status, missedReads = 1.0, '', 0
	while not run.done:
		pushSeqCmd(wait, '', '', status)
		yield # Wait, then see where the aircraft is now.
		where = helper.read('telemetry/LoGetSelfData.LatLongAlt', default=None)
		modelTime = helper.read('telemetry/LoGetModelTime', default=None)
		if not isinstance(where, dict) or modelTime is None:
			missedReads += 1
			if missedReads >= 20:
				raise RuntimeError('DCS stopped reporting the aircraft position, so the drop was not timed.  Finish it by hand.')
			wait, status = 1.0, ''
			continue
		missedReads = 0
		actions, wait, status = run.update((where['Lat'], where['Long']), where['Alt'] * 3.28084, modelTime)
		act(actions, status)


# Sets up a MOAB (GBU-43) drop: fills in the pilot CNI-MU WEAPONS page and, with Release on Automatic, opens the ramp and presses CAUTION and JUMP at the right moments of the run in (see MoabRelease).
# The WEAPONS page is not in the user manual; its layout is from the module's CNI_MU/pages/weapons.lua and the in-game MOAB DROP checklist:
#   L1 = MOAB PI, L2 = RELEASE IAS, L3 = DROP ALT, L4 = LAR RADIUS (computed), L5 = CARP PI (computed), R2 = RUN IN CRS, L6 = <MISSIONS.
# The PI is a waypoint of the flight plan, copied from ACT LEGS.  The run in course is worked out from a second waypoint to the PI, using the coordinates on their WAYPOINT DATA pages.
# A live script: it reads the CNI as it goes.  Flaps and flying the run in are left to the crew.
def MoabDrop(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3

	pushSeqCmd = helper.makePushSeqCmd(seq)
	pilot = CniPilot(pushSeqCmd, helper)

	pushSeqCmd(0, '', '', 'Running MOAB Drop sequence')

	pi = chosenVar(vars, 'pi')
	runInFrom = chosenVar(vars, 'runInFrom')
	autoRelease = bool(pi) and vars.get('release') == 'auto'
	if runInFrom and not pi:
		raise ValueError('Run In From needs a MOAB PI waypoint to run in to.')
	if runInFrom and runInFrom == pi:
		raise ValueError('Run In From and MOAB PI are the same waypoint, so there is no run in course between them.')
	# Check the typed text first, so a character the keypad lacks stops the script before anything is pressed.
	typedFields = []
	for var, selectKey, fieldName in (('releaseIas', 'SELECT_2', 'WEAPONS L2 ... RELEASE IAS'), ('dropAlt', 'SELECT_3', 'WEAPONS L3 ... DROP ALT')):
		text = chosenVar(vars, var)
		if text:
			[cniKey(char) for char in text]
			typedFields.append((text, selectKey, fieldName))

	pilot.clearScratchpad()

	runInCourse = ''
	piPosition = None
	if pi and (runInFrom or autoRelease):
		piPosition = yield from pilot.positionOf(pi, 'MOAB Drop')
	if runInFrom:
		fromPosition = yield from pilot.positionOf(runInFrom, 'MOAB Drop')
		# The CNI works in magnetic courses unless they are marked T.
		runInCourse, course = pilot.magneticRunIn(fromPosition, piPosition)
		pushSeqCmd(0, '', '', f'Run in from {runInFrom} to {pi}: {runInCourse} magnetic ({round(course) % 360:03d} true)')

	if pi:
		# With an empty scratchpad, the left key beside a waypoint copies its name into the scratchpad, which then goes with us to the WEAPONS page.
		row = yield from pilot.showOnLegs(pi, 'MOAB Drop')
		pilot.press(f'SELECT_{row}', f'LEGS L{row} ... {pi} to scratchpad')
		elements = yield from pilot.read()
		if pi not in [elements[ordinal] for ordinal in sorted(elements)][-2:]: # the scratchpad is the last thing on the page, or the last but one when a CNI message follows it
			raise RuntimeError(f'Could not copy {pi} from ACT LEGS into the CNI scratchpad.')

	# MSN -> MISSIONS -> R5 (WEAPONS>)
	pilot.press('MSN', 'MSN ... MISSIONS')
	pilot.press('SELECT_11', 'MISSIONS R5 ... WEAPONS>', 1.0)

	if pi:
		pilot.press('SELECT_1', f'WEAPONS L1 ... MOAB PI {pi}')
		elements = yield from pilot.read()
		# An accepted entry leaves the scratchpad; a refused one stays there.
		problem = entryProblem(elements, '<MISSIONS', pi)
		if problem:
			raise RuntimeError(f'The CNI did not take {pi} as the MOAB PI ({problem}).')

	for typedField in typedFields:
		pilot.typeIntoField(*typedField)
	if runInCourse:
		pilot.typeIntoField(runInCourse, 'SELECT_8', 'WEAPONS R2 ... RUN IN CRS')

	if not autoRelease:
		pushSeqCmd(dt, 'scriptSpeech', 'MOAB drop set up. Check the weapons page. Open ramp and door near the drop point, press caution at one minute, and jump at the drop point.')
		return seq

	# The aircraft never releases a MOAB itself (COMPUTER DROP does nothing for it), so the rest of the checklist is done here:
	# AUX pump on and cabin depressurized now, then ramp and door, CAUTION and JUMP timed from the aircraft's position as it runs in.
	pushSeqCmd(dt, 'HYDRAULICS.aux_pump', 1) # AUX PUMP switch ... ON
	pushSeqCmd(dt, 'PLANE_ATM.cmd_3012', 4) # Pressurization Mode knob ... AUX VENT (depressurizes at about 3,000 ft/min), 0 = CONST ALT, 1 = MAN, 2 = AUTO, 3 = NO PRESS, 4 = AUX VENT
	pushSeqCmd(dt, 'scriptSpeech', 'MOAB drop set up. Automatic release armed. Fly the run in at the drop altitude.')

	def act(actions, status):
		for action in actions:
			if action == 'ramp':
				# The switch springs back from OPEN to OFF, which stops the ramp, so it is held until 'rampOff'.  Held for more than 8 sec it also opens a cabin that is still pressurized.
				pushSeqCmd(0, 'MECH_INTERFACE.ramp_ctrl', 2, 'RAMP/DOOR switch ... hold OPEN') # 0 = CLOSE, 1 = OFF, 2 = OPEN
				pushSeqCmd(0, 'scriptSpeech', 'Opening ramp and door.')
			elif action == 'rampOff':
				pushSeqCmd(0, 'MECH_INTERFACE.ramp_ctrl', 1, 'RAMP/DOOR switch ... OFF')
			elif action == 'caution':
				pushSeqCmd(0, 'MECH_INTERFACE.airdrop_caution', 1, 'CAUTION ... press')
				pushSeqCmd(0.3, 'MECH_INTERFACE.airdrop_caution', 0)
				if 'jump' not in actions:
					pushSeqCmd(0, 'scriptSpeech', 'One minute.')
			elif action == 'jump':
				pushSeqCmd(0, 'MECH_INTERFACE.airdrop_jump', 1, f'JUMP ... press ({status})')
				pushSeqCmd(0.3, 'MECH_INTERFACE.airdrop_jump', 0)
				pushSeqCmd(0, 'scriptSpeech', 'Green light. MOAB away.')
			elif action == 'tooClose':
				pushSeqCmd(0, 'scriptSpeech', 'Too close to the target. No drop. Go around.')

	yield from flyRunIn(pushSeqCmd, helper, MoabRelease(piPosition), act)

	# 30 sec after the drop, put the lights out and close up.  CAUTION once switches the green jump light back to caution; CAUTION again turns it off.
	pushSeqCmd(30, 'MECH_INTERFACE.airdrop_caution', 1, 'CAUTION ... press: jump light back to caution')
	pushSeqCmd(0.3, 'MECH_INTERFACE.airdrop_caution', 0)
	pushSeqCmd(1.0, 'MECH_INTERFACE.airdrop_caution', 1, 'CAUTION ... press again: light off')
	pushSeqCmd(0.3, 'MECH_INTERFACE.airdrop_caution', 0)
	pushSeqCmd(dt, 'scriptSpeech', 'Closing ramp and door.')
	pushSeqCmd(dt, 'MECH_INTERFACE.ramp_ctrl', 0, 'RAMP/DOOR switch ... CLOSE') # 0 = CLOSE, 1 = OFF, 2 = OPEN.  Coming from OPEN this also ends that hold.
	pushSeqCmd(MoabRelease.RAMP_HOLD, 'MECH_INTERFACE.ramp_ctrl', 1, 'RAMP/DOOR switch ... OFF')
	pushSeqCmd(dt, 'scriptSpeech', 'Ramp and door closed. MOAB drop complete.')

	return seq


###############################################################################
###############################################################################
# CARP Airdrop: sets up a CARP (Computed Air Release Point) container drop on the pilot CNI-MU and, with COMPUTER DROP on AUTO, works the airdrop panel around the aircraft's own green and red light.
#
# Nothing here is made up.  Every input is one entry of CARP INIT 1/5 to 4/5 as the user manual's CNI-MU chapter describes it, under the name the CNI gives it, and a blank one leaves the CNI as it is.
# What is filled in automatically is what the manual defines and DCS can supply:
#   RUN IN CRS          the magnetic course from the Run In From waypoint to the PI waypoint
#   ALT W/V, SFC W/V    the mission's wind over the PI, averaged over the heights the load falls through (see carpFallWinds), or no wind if WINDS says so; WINDS on CARP PROG is set to ENT either way
#   ALT TEMP, SFC TEMP  "the air temperature at the drop altitude" and "at the PI": the SAT on PROGRESS 2/4, taken to those heights by the standard 1.98 deg C per 1,000 ft
#   ALTIMETER SETTING   "the barometer setting at the PI": the mission's QNH
#   DZ ELEV             the PI waypoint's elevation, which CARP INIT 4/5 shows as PI ELEVATION
# The load is always CDS.  MIN DROP HT is the CNI's own: it works it out from the chute and the weight.
#
# Page flow and entry formats, each tried on the live CNI:
#   LEGS R-key -> WAYPOINT DATA -> R6 (MFP>) -> MISSIONS -> R2: CARP INIT 1/5 with that waypoint as the PI, a provisional (MOD) change that EXEC activates.
#   1/5: L3 LENGTH LE-TE (yd), R3 LE-PI (yd, below LE-TE), L4 SD DIST (NM), R4 TP DIST (NM, above SD DIST), L5 RUN IN CRS (magnetic; the CNI adds the true course), R5 DZ ESC (NM, 0.5 until entered).
#   2/5: L1 steps LOAD (PER / CDS / HE / BDL-OTH), L3 CHUTE/# (the name copied from CHUTE LIST at R5, "/3" typed after it; 1 to 3), L4 CAS (140 until entered), R1 FUS STA (1017 until entered),
#        R2 steps RELEASE SYS (NA / CRS / TOW for CDS), R3 ELEM WT/QTY ("882/4").
#   3/5: L1 ALT W/V and L3 SFC W/V ("270/15", degrees true), R1 ALT TEMP and R3 SFC TEMP (deg C, "-10"), R5 ALTIMETER SETTING (inches "29.85" or millibars "1005").
#        Until one is entered the CNI shows the aircraft's own SAT as SFC TEMP: the temperature up where it is flying, not at the PI.
#   4/5: R1 DROP ALTITUDE (ft), L5 MIN DROP HT (ft; the CNI shows its own once chute and weight are in), R5 DZ ELEV (ft; refused unless above PI ELEVATION, so the PI's own elevation goes in as one foot more).
#        The manual wants one of two sets: MIN DROP HT with DZ ELEV, or RQD CLNC HT with OBSTR ELEV.  Entering one dashes the other out.
#   5/5: the ballistics, which stay empty boxes until the CNI has all it needs.
# A rejected entry stays in the scratchpad with a message after it; an accepted one leaves CARP PROG> as the last thing on the page.

# What RELEASE SYS / EXIT offers on CARP INIT 2/5 for each load type.  The page lists every load type whichever is selected, so this is how the selected one is told.
CARP_LOAD_TELLTALES = {'cds': 'CRS', 'he': 'EXTR', 'bdl': 'RACK', 'per': 'RAMP'}

def carpLoadShown(elements):
	"""The load type selected on CARP INIT 2/5 ('cds', 'he', 'bdl' or 'per'), or None if the page shown isn't that one."""
	values = set(elements.values())
	return next((load for load, telltale in CARP_LOAD_TELLTALES.items() if telltale in values), None)


CNI_ELEMENT_IDS = 'custom.CNI_ELEMENT_IDS' # As CNI_ELEMENTS, with each element's name: 'ordinal=name|value;'
CARP_CDS_RELEASES = ('NA', 'CRS', 'TOW')

def carpReleaseIds(idDump):
	"""{option: element name} for the RELEASE SYS options of a CDS load on CARP INIT 2/5, from a custom.CNI_ELEMENT_IDS read; {} if they aren't all there."""
	entries = []
	for chunk in (idDump if isinstance(idDump, str) else '').split(';'):
		ordinal, separator, rest = chunk.partition('=')
		name, bar, value = rest.partition('|')
		if separator and bar:
			entries.append((name, value))
	values = [value for _, value in entries]
	if 'RELEASE SYS' not in values:
		return {}
	ids = {value: name for name, value in entries[values.index('RELEASE SYS') + 1:] if value in CARP_CDS_RELEASES}
	return ids if len(ids) == len(CARP_CDS_RELEASES) else {}


def carpReleaseSelected(states):
	"""Which RELEASE SYS option is selected in each of the three states the R2 key steps through, given each state's {option: element name}.

	The page prints all three options whichever is selected, so its text never says.  But each option is drawn by one element when selected and another when not:
	over the three states an option's selected element turns up once and its unselected one twice.  So in each state the selected option is the one whose element is seen in no other state.
	(With only two options, as the other load types have, both elements change at every press and the two states can't be told apart.)
	Returns None if the states don't work out to one selection each.
	"""
	if len(states) != 3 or any(set(state) != set(CARP_CDS_RELEASES) for state in states):
		return None
	selected = []
	for state in states:
		alone = [option for option in CARP_CDS_RELEASES if sum(other[option] == state[option] for other in states) == 1]
		if len(alone) != 1:
			return None
		selected.append(alone[0])
	return selected if sorted(selected) == sorted(CARP_CDS_RELEASES) else None


def carpInitPage(elements):
	"""(title, page, pages) of the CARP INIT page shown, e.g. ('MOD CARP  1 INIT', 2, 5), or None if the CNI shows something else.  A single stage CARP has 5 pages, a two stage one 6."""
	values = [elements[ordinal] for ordinal in sorted(elements)]
	title = next((value for value in values if 'CARP' in value and value.endswith('INIT') and '<' not in value), None)
	pageOfPages = next((value for value in values if re.fullmatch(r'\d+/\d+', value)), None)
	if title is None or pageOfPages is None:
		return None
	page, pages = (int(number) for number in pageOfPages.split('/'))
	return title, page, pages


def carpFieldShown(elements, label):
	"""What a CARP INIT page shows for a field: the element after its label ('LENGTH LE-TE' -> '1000YD', or ']]]]]YD' while it is empty).  None if the label isn't on the page."""
	values = [elements[ordinal] for ordinal in sorted(elements)]
	return values[values.index(label) + 1] if label in values[:-1] else None


def carpNumberShown(elements, label):
	"""The number a CARP INIT field shows ('10.0NM' -> 10.0, '225FT' -> 225.0), or None while it is empty boxes or dashes."""
	match = re.match(r'-?\d+(\.\d+)?', carpFieldShown(elements, label) or '')
	return float(match.group(0)) if match else None


def carpPiShown(elements):
	"""(waypoint name, (latitude, longitude)) of the PI on CARP INIT 1/5 ('*LL02', 'N69^03.14  E018^34.05'), or None while the CARP has no PI."""
	values = [elements[ordinal] for ordinal in sorted(elements)]
	if 'LBL/IDENT' not in values or 'PI POSITION' not in values:
		return None
	name = values[values.index('LBL/IDENT') + 1]
	match = re.fullmatch(r'([NS])(\d{2})\^(\d{2}\.\d+)\s+([EW])(\d{3})\^(\d{2}\.\d+)', values[values.index('PI POSITION') + 1] if values.index('PI POSITION') + 1 < len(values) else '')
	if not match or not name.strip('-'):
		return None
	latitude = (int(match[2]) + float(match[3]) / 60) * (1 if match[1] == 'N' else -1)
	longitude = (int(match[5]) + float(match[6]) / 60) * (1 if match[4] == 'E' else -1)
	return name, (latitude, longitude)


def carpPiElevationShown(elements):
	"""The PI ELEVATION in ft shown on CARP INIT 4/5 ('224FT'), which the CNI takes from the PI waypoint; None while it is empty boxes."""
	match = re.fullmatch(r'(-?\d+)FT', carpFieldShown(elements, 'PI ELEVATION') or '')
	return int(match.group(1)) if match else None


def carpDropAltitudeShown(elements):
	"""The DROP ALTITUDE in ft shown on CARP INIT 4/5, or None while it is empty.  The page draws it at the right of the MIN DROP HT line, which makes it the element just before the PI ELEVATION label."""
	values = [elements[ordinal] for ordinal in sorted(elements)]
	if 'PI ELEVATION' not in values[1:]:
		return None
	match = re.fullmatch(r'(\d+)FT', values[values.index('PI ELEVATION') - 1])
	return int(match.group(1)) if match else None


# The entries CARP INIT 1/5 to 3/5 need before the CNI has a release point.  An empty one is drawn as boxes (']]]]]YD').
CARP_REQUIRED = {
	1: ('LENGTH LE-TE', 'LE-PI', 'SD DIST', 'TP DIST', 'RUN IN CRS'),
	2: ('CHUTE/#', 'ELEM WT/QTY'),
	3: ('ALT W/V', 'SFC W/V', 'ALT TEMP'),
}

def carpEmptyFields(elements):
	"""The entries the CARP INIT page shown still needs, by the names the page gives them; [] if it has them all."""
	shown = carpInitPage(elements)
	if shown is None:
		return []
	page = shown[1]
	if page in CARP_REQUIRED:
		return [label for label in CARP_REQUIRED[page] if ']' in (carpFieldShown(elements, label) or ']')]
	if page == 4:
		hasNumber = lambda label: carpNumberShown(elements, label) is not None
		empty = [] if carpDropAltitudeShown(elements) is not None else ['DROP ALTITUDE']
		# The manual's two sets for the minimum drop altitude: MIN DROP HT with DZ ELEV, or RQD CLNC HT (500 ft until entered) with OBSTR ELEV.
		if not hasNumber('OBSTR ELEV'):
			empty += [label for label in ('MIN DROP HT', 'DZ ELEV') if not hasNumber(label)]
		return empty
	if page == 5:
		return ['the ballistics on CARP INIT 5/5'] if any(']' in value for value in elements.values()) else []
	return []


# What the CNI says, after the scratchpad, about a drop it will not make as entered.
CARP_ADVISORIES = {
	'DROP ALT BELOW MIN': 'The C N I says the drop altitude is below the minimum.',
	'OVER MAX AIRDROP WT': 'The C N I says the load is over the maximum airdrop weight.',
}

def carpAdvisory(elements):
	values = [elements[ordinal] for ordinal in sorted(elements)]
	return next((value for value in reversed(values[-2:]) if value in CARP_ADVISORIES), None)


# The user reported on 2026-11-30 that wind did not act on an airdropped load in DCS, and on 2026-12-22 asked for the wind to be used.  The WINDS choice of the script has both:
# if loads land wide by the wind drift with the mission wind and on the PI without it, DCS still doesn't blow them about.
# Either way the CNI is made to use the entered winds, not the ones it senses at the aircraft.
CARP_NO_WIND = '360/00'
CARP_PROBE_KNOTS = 30 # strength of the probe wind (see carpProbeWind)
CARP_WIND_SAMPLES = 9 # heights between the PI and the drop altitude at which the wind is read

def windEntry(windVector):
	"""A CNI wind entry 'DDD/SS' (true direction the wind comes from, knots) from a DCS wind vector.

	windVector is the air's velocity in m/s along world x (north), y (up) and z (east), i.e. where the wind is blowing to: [x, y, z] from LoGetWindAtPoint or {x, y, z} from LoGetVectorWindVelocity.
	Checked in game: a vector of x 3.0, z -9.8 was shown by the CNI as sensed wind 107/20, which is this conversion with no magnetic variation taken off (it was 10 deg there).
	"""
	north, east = (windVector['x'], windVector['z']) if isinstance(windVector, dict) else (windVector[0], windVector[2])
	knots = round(math.hypot(north, east) * 1.943844)
	comesFrom = (math.degrees(math.atan2(east, north)) + 180) % 360
	return f'{round(comesFrom - 1) % 360 + 1:03d}/{knots:02d}'


def carpWindAsEntered(wind):
	"""A wind 'DDD/SS' as CARP INIT 3/5 has to be given it: with the direction turned right round.

	Found on the live CNI (2026-11-20), run in 294 true with the real wind from 107 at 20 kt, a tailwind that carries the load on past the release point:
	entered as 107/20 the CNI put the release point 3,568 yd LONG of the PI, entered as 287/20 it put it 4,262 yd SHORT, and with no wind 351 yd short.
	So the CARP pages take the direction as where the wind blows to, though the CNI shows its own sensed wind, like the manual, by where it comes from.
	"""
	if wind == CARP_NO_WIND:
		return wind
	match = re.fullmatch(r'(\d{1,3})/(\d{1,3})', wind)
	return f'{(int(match[1]) + 179) % 360 + 1:03d}/{match[2]}' if match else wind


def tailwindKnots(winds, trueCourse):
	"""The part of the average of some 'DDD/SS' winds (direction they come from) that blows along a course: positive from behind."""
	parts = [re.fullmatch(r'(\d{1,3})/(\d{1,3})', wind) for wind in winds]
	if not parts or not all(parts):
		return None
	return sum(-int(part[2]) * math.cos(math.radians(int(part[1]) - trueCourse)) for part in parts) / len(parts)


def carpFallWinds(helper, piPosition, piElevationFeet, dropAltitudeFeet):
	"""(ALT W/V, SFC W/V) as 'DDD/SS' the wind comes from, for a load falling from the drop altitude to the PI (both ft above sea level).  None if DCS doesn't give the wind.

	The CNI drifts the load with the average of the two entries.  The real wind can change with height in other ways than evenly between them, and under its chutes the load spends about
	the same time at every height, so the wind is read at evenly spaced heights over the PI.  ALT W/V is the wind at the drop altitude;
	SFC W/V is what makes the average of the two entries the average of all the heights, so it is not always the wind on the ground.
	"""
	latitude, longitude = piPosition
	world = helper.read(f'telemetry/LoGeoCoordinatesToLoCoordinates({longitude:.6f},{latitude:.6f})', default=None)
	if not isinstance(world, dict):
		return None
	winds = []
	bottom, top = piElevationFeet * 0.3048 + 10, dropAltitudeFeet * 0.3048
	for step in range(CARP_WIND_SAMPLES):
		height = bottom + (top - bottom) * step / (CARP_WIND_SAMPLES - 1)
		call = f"telemetry/LoGetWindAtPoint({world['x']:.1f},{height:.1f},{world['z']:.1f},false)"
		wind = helper.read(call, default=None)
		if wind is None:
			wind = helper.read(call, default=None) # DCS now and then misses a query, so ask twice
		if not isinstance(wind, list) or len(wind) < 3:
			return None
		winds.append(wind)
	aloft = winds[-1]
	surface = [2 * sum(wind[axis] for wind in winds) / len(winds) - aloft[axis] for axis in range(3)]
	return windEntry(aloft), windEntry(surface)


def carpProbeWind(winds):
	"""A wind entered before the real ones to find out whether CARP PROG has WINDS at ENT or SEN: swapping it for them moves the release point only when the entered winds are in use.

	It blows against the first of the real winds, so it is never the same as them.
	"""
	return f'{(int(winds[0][:3]) + 179) % 360 + 1:03d}/{CARP_PROBE_KNOTS}'


def releaseShortYards(releasePoint):
	"""How far short of the PI a CARP PROG release point is, in yd: '351SH/...' -> 351, '3568LG/...' -> -3568."""
	match = re.match(r'(\d+)(SH|LG)', releasePoint or '')
	return None if match is None else int(match[1]) * (1 if match[2] == 'SH' else -1)


def progressSat(elements):
	"""The Static Air Temperature in deg C on PROGRESS 2/4 ('SAT', '-6^C'), or None if the CNI shows another page."""
	match = re.fullmatch(r'(-?\d+)\^C', carpFieldShown(elements, 'SAT') or '')
	return int(match.group(1)) if match else None


LAPSE_RATE = 1.98 # deg C per 1,000 ft: the standard atmosphere, which DCS follows.  Checked in game: a mission set to 14 deg C at sea level showed SAT -6 at 10,040 ft.

def temperatureAt(feet, sat, aircraftFeet):
	"""The air temperature at a height in ft above sea level, from the SAT the aircraft measures at the height it is flying."""
	return round(sat + LAPSE_RATE * (aircraftFeet - feet) / 1000)


def carpMessage(elements):
	"""What the CNI is telling the crew about the CARP run in, from the messages it puts after the scratchpad on whatever page is shown.

	Returns 'slowdown', 'minutes' (x MIN UNTIL CARP), 'seconds' (x SEC UNTIL CARP), 'green', 'red', 'deviation' (CARP VERT / XTRK: the aircraft will not give a green light), or None.
	The messages are the aircraft's own CARP solution, which is the only thing that knows where the release point is: at altitude the wind puts it miles from the PI.
	"""
	for value in reversed([elements[ordinal] for ordinal in sorted(elements)]):
		if value == 'SLOWDOWN':
			return 'slowdown'
		if value == 'GREEN LIGHT':
			return 'green'
		if value == 'RED LIGHT':
			return 'red'
		if re.fullmatch(r'\d+ MIN UNTIL CARP', value):
			return 'minutes'
		if re.fullmatch(r'\d+ SEC UNTIL CARP', value):
			return 'seconds'
		if re.fullmatch(r'CARP (VERT|XTRK|VERT/XTRK)', value):
			return 'deviation'
	return None


CAUTION_LIGHT = 'custom.AIRDROP_CAUTION_LIGHT' # the CAUTION (red jump) light itself, not its button: config/customControls/C-130J-30.json

def cautionLightOn(helper):
	"""True or False for the CAUTION light, None when it can't be read (an app from before the light was added to the custom controls)."""
	try:
		return float(helper.read(CAUTION_LIGHT, default=None)) > 0.5
	except (TypeError, ValueError):
		return None


# The script var behind each typed CARP INIT entry, and where each entry goes: page and line select key (SELECT_1 to 6 are L1 to L6, SELECT_7 to 12 are R1 to R6).
CARP_ENTRY_VARS = {
	'SD DIST': 'sdDist', 'TP DIST': 'tpDist', 'DZ ESC': 'dzEsc',
	'CAS': 'cas', 'FUS STA': 'fusSta',
	'ALT TEMP': 'altTemp', 'SFC TEMP': 'sfcTemp', 'ALTIMETER SETTING': 'altimeter',
	'DROP ALTITUDE': 'dropAlt', 'MIN DROP HT': 'minDropHeight', 'DZ ELEV': 'dzElev',
}
CARP_ENTRY_KEYS = {
	'LENGTH LE-TE': (1, 'SELECT_3'), 'LE-PI': (1, 'SELECT_9'), 'SD DIST': (1, 'SELECT_4'), 'TP DIST': (1, 'SELECT_10'), 'RUN IN CRS': (1, 'SELECT_5'), 'DZ ESC': (1, 'SELECT_11'),
	'CHUTE/#': (2, 'SELECT_3'), 'CAS': (2, 'SELECT_4'), 'FUS STA': (2, 'SELECT_7'), 'ELEM WT/QTY': (2, 'SELECT_9'),
	'ALT W/V': (3, 'SELECT_1'), 'SFC W/V': (3, 'SELECT_3'), 'ALT TEMP': (3, 'SELECT_7'), 'SFC TEMP': (3, 'SELECT_9'), 'ALTIMETER SETTING': (3, 'SELECT_11'),
	'DROP ALTITUDE': (4, 'SELECT_7'), 'MIN DROP HT': (4, 'SELECT_5'), 'DZ ELEV': (4, 'SELECT_11'),
}

# The drop zone every drop gets, set by the user: 1,000 yd long with the PI 100 yd in, so the first item is aimed at the PI waypoint and the rest have 900 yd beyond it before the red light.
CARP_DROP_ZONE = {'LENGTH LE-TE': '1000', 'LE-PI': '100'}

# Messages of the manual's scratchpad message list that have nothing to do with the drop but sit in the way of the ones that do.
CNI_OTHER_MESSAGES = ('RESET ALT SEL?', 'END OF FLIGHT PLAN', 'LAST LEG', 'OFF PLANNED ALTITUDE', 'HEADING HOLD ACTIVE')

CARP_RAMP_HOLD = 50 # sec to hold the RAMP/DOOR switch at OPEN or CLOSE (it springs back to OFF, which stops the ramp).  Timed in game: ramp and door take 35 sec to reach fully open, after up to 8 sec of waiting if the cabin is still pressurized.
CARP_RAMP_TRAVEL = 43 # sec after OPEN by which the ramp and door are sure to be fully open: the 35 and the 8 above
CARP_CLEAR_TIME = 20 # sec from the red light to closing the ramp and door, for the last of the load to be clear of them

def CarpAirdrop(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3

	pushSeqCmd = helper.makePushSeqCmd(seq)
	pilot = CniPilot(pushSeqCmd, helper, fast=True)

	pushSeqCmd(0, '', '', 'Running CARP Airdrop sequence')

	pi = chosenVar(vars, 'pi')
	runInFrom = chosenVar(vars, 'runInFrom')
	if not pi or pi == SELECT_WAYPOINT:
		pushSeqCmd(dt, 'scriptSpeech', 'No P I waypoint selected. Pick the P I waypoint in the CARP Airdrop script, then start it again.')
		return seq
	for waypoint in (pi, runInFrom):
		if isCarpPoint(waypoint):
			raise ValueError(f'{waypoint} is a point of a CARP already in the flight plan, not a waypoint of yours.  Reset the flight plan, select the script again and pick your own waypoints.')
	if runInFrom == pi:
		raise ValueError('Run In From and PI Waypoint are the same waypoint, so there is no run in course between them.')
	chute = chosenVar(vars, 'chute')
	releaseSys = chosenVar(vars, 'releaseSys')
	useWind = vars.get('wind') != 'none'
	course = None # degrees true, once the run in is known
	if releaseSys and releaseSys not in CARP_CDS_RELEASES:
		raise ValueError(f'RELEASE SYS must be one of {", ".join(CARP_CDS_RELEASES)}.')
	try:
		chuteCount = int(chosenVar(vars, 'chuteCount') or 1)
	except ValueError:
		raise ValueError('CHUTE # must be a whole number.')

	# What is typed, by the name CARP INIT gives each field.  Blank: the field is left as it is, or filled in from DCS further down.
	entries = {field: chosenVar(vars, var) for field, var in CARP_ENTRY_VARS.items()}
	weight = chosenVar(vars, 'elemWeight')
	entries['ELEM WT/QTY'] = f"{weight}/{chosenVar(vars, 'qty') or 1}" if weight else '' # one CNI entry, "882/4": without a weight there is nothing to enter
	entries['RUN IN CRS'] = ''
	entries.update(CARP_DROP_ZONE)
	# Check the typed text first, so a character the keypad lacks stops the script before anything is pressed.
	for text in entries.values():
		[cniKey(char) for char in text]

	def typed(field):
		try:
			return float(entries[field])
		except ValueError:
			return None

	def refused(text, field, problem):
		return RuntimeError(f'The CNI did not take {text} for {field} ({problem}).')

	# To save a page read per entry, an entry isn't checked straight after its line key.  A refused entry stays in the scratchpad, so it shows up at the next read anyway:
	# when the next value is typed (the scratchpad then starts with the old text instead of showing the new one), or when the page is next looked at.
	unconfirmed = [] # [(text, field)] of the entry made last

	def confirmLast(elements):
		if unconfirmed:
			text, field = unconfirmed.pop()
			problem = entryProblem(elements, 'CARP PROG>', text)
			if problem:
				raise refused(text, field, problem)

	def enter(field):
		text = entries[field]
		page, selectKey = CARP_ENTRY_KEYS[field]
		number = int(selectKey[7:])

		def lastWasRefused(elements):
			if unconfirmed and not text.startswith(unconfirmed[0][0]):
				lastText, lastField = unconfirmed[0]
				values = [elements[ordinal] for ordinal in sorted(elements)]
				trailing = values[len(values) - values[::-1].index('CARP PROG>'):] if 'CARP PROG>' in values else []
				if any(value.startswith(lastText) for value in trailing):
					raise refused(lastText, lastField, f'it shows {trailing[-1]!r}')

		yield from pilot.typeChecked(text, lastWasRefused)
		unconfirmed.clear() # the scratchpad showed exactly the new text, so the entry before it had been taken
		pilot.press(selectKey, f"CARP INIT {page}/5 {'L' if number <= 6 else 'R'}{number if number <= 6 else number - 6} ... {field} {text}")
		unconfirmed.append((text, field))

	def showing(number):
		"""The elements of CARP INIT page number, which must be the page shown."""
		elements = yield from pilot.read()
		confirmLast(elements)
		shown = carpInitPage(elements)
		if shown is None or shown[1] != number:
			raise RuntimeError(f'Expected CARP INIT page {number} on the pilot CNI, but it shows {shown[0] + " page " + str(shown[1]) if shown else "another page"}.')
		return elements

	yield from pilot.clearScratchpadIfNeeded()

	# The flight plan as it is right now, whatever the dropdowns listed when the script was selected.
	# A CARP already in it is never built on (set by the user, 2026-11-30): its points (*TP, *SD, *CARP, *DZESC) mean the flight plan has to be reset first.
	walk = LegsWalk()
	while walk.key:
		pilot.press(walk.key, f'{walk.key} ... reading the flight plan on ACT LEGS')
		walk.show((yield from pilot.read()))
	carpPoints = [name for name in walk.names if isCarpPoint(name)]
	if carpPoints:
		pushSeqCmd(0, '', '', f"The flight plan already has CARP points ({', '.join(carpPoints)}).  Nothing was changed.")
		pushSeqCmd(dt, 'scriptSpeech', 'The flight plan already has CARP points. Reset your waypoints, select the CARP Airdrop script again, then run it again.')
		return seq
	gone = [waypoint for waypoint in (pi, runInFrom) if waypoint and waypoint not in walk.names]
	if gone:
		pushSeqCmd(0, '', '', f"Not in the flight plan now: {', '.join(gone)}.  It has: {', '.join(walk.names) or 'no waypoints'}.  Nothing was changed.")
		pushSeqCmd(dt, 'scriptSpeech', 'The waypoints picked are not in the flight plan any more. Select the CARP Airdrop script again to refresh the lists, pick the waypoints, then run it again.')
		return seq

	# The air temperature first, while no CARP page is open: PROGRESS 2/4 shows the SAT the aircraft measures at the height it is flying.
	sat = aircraftFeet = None
	if not (entries['ALT TEMP'] and entries['SFC TEMP']):
		pilot.press('INDEX', 'INDEX')
		pilot.press('SELECT_12', 'INDEX R6 ... PROGRESS>')
		pilot.press('NEXT', 'NEXT ... PROGRESS 2/4')
		sat = progressSat((yield from pilot.read()))
		where = helper.read('telemetry/LoGetSelfData.LatLongAlt', default=None)
		if isinstance(where, dict) and isinstance(where.get('Alt'), (int, float)):
			aircraftFeet = where['Alt'] / 0.3048

	if runInFrom:
		fromPosition = yield from pilot.positionOf(runInFrom, 'CARP Airdrop')
	# Read the PI last: its WAYPOINT DATA page is where the CARP gets tied into the route, with the MFP prompt.
	piPosition = yield from pilot.positionOf(pi, 'CARP Airdrop')
	pilot.press('SELECT_12', 'WAYPOINT DATA R6 ... MFP>')
	elements = yield from pilot.read()
	if carpInitPage(elements) is None:
		# From a plain waypoint MFP> goes to MISSIONS, where R2 opens CARP INIT with the waypoint as the PI.
		pilot.press('SELECT_8', 'MISSIONS R2 ... CARP INIT>')
		elements = yield from pilot.read()
	shown = carpInitPage(elements)
	if shown is None or shown[1] != 1 or pi not in elements.values():
		raise RuntimeError(f'Could not open CARP INIT for {pi} from its WAYPOINT DATA page.')
	if carpInitPage(elements)[2] != 5:
		raise RuntimeError('The CARP is set to two stages (CARP INIT has 6 pages).  This script sets up a single stage drop: select STAGE 1 at CARP INIT 2/5 L2, then run it again.')
	if runInFrom:
		entries['RUN IN CRS'], course = pilot.magneticRunIn(fromPosition, piPosition)
		pushSeqCmd(0, '', '', f"Run in from {runInFrom} to {pi}: {entries['RUN IN CRS']} magnetic ({round(course) % 360:03d} true)")

	# 1/5, the drop zone.  The CNI keeps the PI inside the zone (LE-PI below LENGTH LE-TE) and the turn point outside the slowdown point (TP DIST above SD DIST) at every entry,
	# so when a CARP that has them is changed, the order within each pair depends on what it holds now.
	order = ['LENGTH LE-TE', 'LE-PI', 'SD DIST', 'TP DIST', 'RUN IN CRS', 'DZ ESC']

	def first(field, other):
		order.remove(field)
		order.insert(order.index(other), field)

	lePiNow, tpDistNow = carpNumberShown(elements, 'LE-PI'), carpNumberShown(elements, 'TP DIST')
	if entries['LE-PI'] and lePiNow is not None and typed('LENGTH LE-TE') is not None and typed('LENGTH LE-TE') <= lePiNow:
		first('LE-PI', 'LENGTH LE-TE')
	if entries['TP DIST'] and tpDistNow is not None and typed('SD DIST') is not None and typed('SD DIST') >= tpDistNow:
		first('TP DIST', 'SD DIST')
	for field in order:
		if entries[field]:
			yield from enter(field)

	# 2/5, the load: always CDS.  L1 steps to the next load type, so press until the page shows it.
	pilot.press('NEXT', 'NEXT ... CARP INIT 2/5')
	elements = yield from showing(2)
	for _ in CARP_LOAD_TELLTALES:
		if carpLoadShown(elements) == 'cds':
			break
		pilot.press('SELECT_1', 'CARP INIT 2/5 L1 ... LOAD next type')
		elements = yield from pilot.read()
	else:
		raise RuntimeError('Could not select the CDS load type on CARP INIT 2/5.')
	if releaseSys:
		# RELEASE SYS: R2 steps through the three choices.  Step right round once to learn which state has which selected, then on to the one wanted.
		states = []
		for step in range(3):
			if step:
				pilot.press('SELECT_8', 'CARP INIT 2/5 R2 ... RELEASE SYS next choice')
			pushSeqCmd(pilot.drawTime, '', '', 'Reading the CNI')
			yield
			states.append(carpReleaseIds(helper.read(CNI_ELEMENT_IDS, default='')))
		selected = carpReleaseSelected(states)
		if selected is None:
			raise RuntimeError('Could not tell which RELEASE SYS choice is selected on CARP INIT 2/5.  Set it by hand, and set RELEASE SYS to "Leave as is".')
		for _ in range((selected.index(releaseSys) - 2) % 3): # two presses in, we are at the third state
			pilot.press('SELECT_8', f'CARP INIT 2/5 R2 ... RELEASE SYS towards {releaseSys}')
		pushSeqCmd(0, '', '', f'RELEASE SYS was {selected[0]}, now {releaseSys}')
	if chute:
		# CHUTE/#: the name is copied from CHUTE LIST ("-" can't be relied on from the keypad), and how many are on each item typed on after it, "G-12D/3".
		unconfirmed.clear() # the reads just above showed CARP INIT 2/5 with nothing left over
		pilot.press('SELECT_11', 'CARP INIT 2/5 R5 ... CHUTE LIST>')
		listed = yield from pilot.read()
		chutes = [listed[ordinal] for ordinal in sorted(listed) if re.fullmatch(r'G-\w+', listed[ordinal])]
		if chute not in chutes:
			raise RuntimeError(f'{chute} is not on the CNI CHUTE LIST ({", ".join(chutes) or "nothing listed"}).')
		position = chutes.index(chute) # L1-L5 down the left, then R1-R5
		pilot.press(f'SELECT_{position + 1 if position < 5 else position + 2}', f'CHUTE LIST ... {chute} to scratchpad')
		pilot.press('SELECT_6', 'CHUTE LIST L6 ... <CARP INIT')
		yield from showing(2)
		chuteEntry = chute
		if chuteCount > 1:
			chuteEntry = f'{chute}/{chuteCount}'
			pilot.typeKeys(f'/{chuteCount}', 0.05)
			shown = yield from pilot.read(0.12)
			if chuteEntry not in [shown[ordinal] for ordinal in sorted(shown)][-2:]:
				raise RuntimeError(f'The CNI scratchpad does not show {chuteEntry!r} after adding the chute count to the chute name.')
		pilot.press('SELECT_3', f'CARP INIT 2/5 L3 ... CHUTE/# {chuteEntry}')
		unconfirmed.append((chuteEntry, 'CHUTE/#'))
	for field in ('CAS', 'FUS STA', 'ELEM WT/QTY'):
		if entries[field]:
			yield from enter(field)

	# 4/5, the vertical profile, ahead of 3/5: the weather is wanted for the drop altitude and the PI elevation that this page shows.
	pilot.press('NEXT', 'NEXT ... CARP INIT 3/5')
	pilot.press('NEXT', 'NEXT ... CARP INIT 4/5')
	yield from showing(4)
	for field in ('DROP ALTITUDE', 'MIN DROP HT'):
		if entries[field]:
			yield from enter(field)
	elements = yield from showing(4)
	piElevationFeet = carpPiElevationShown(elements)
	if not entries['DZ ELEV'] and piElevationFeet is not None and carpNumberShown(elements, 'OBSTR ELEV') is None:
		# No DZ ELEV typed and no OBSTR ELEV in its place: the drop zone's elevation is the PI waypoint's own.  The CNI refuses a DZ ELEV that is not above PI ELEVATION, so one foot more.
		dzElevNow = carpNumberShown(elements, 'DZ ELEV')
		if dzElevNow is None or dzElevNow <= piElevationFeet:
			entries['DZ ELEV'] = str(piElevationFeet + 1)
	if entries['DZ ELEV']:
		yield from enter('DZ ELEV')
		elements = yield from showing(4)
	if not entries['DROP ALTITUDE']:
		# No DROP ALTITUDE typed: the lowest one the CNI allows, which is the manual's minimum drop altitude, MIN DROP HT above DZ ELEV, taken up to the next 50 ft so rounding can't put it below.
		minDropHeight, dzElevShown = carpNumberShown(elements, 'MIN DROP HT'), carpNumberShown(elements, 'DZ ELEV')
		if minDropHeight is not None and dzElevShown is not None:
			entries['DROP ALTITUDE'] = str(math.ceil((dzElevShown + minDropHeight) / 50) * 50)
			yield from enter('DROP ALTITUDE')
			elements = yield from showing(4)
			pushSeqCmd(0, '', '', f"DROP ALTITUDE {entries['DROP ALTITUDE']} ft: MIN DROP HT {minDropHeight:.0f} ft above DZ ELEV {dzElevShown:.0f} ft")
			pushSeqCmd(0, 'scriptSpeech', f"Drop altitude {entries['DROP ALTITUDE']} feet.")
		else:
			pushSeqCmd(0, '', '', 'CARP INIT 4/5 shows no MIN DROP HT with a DZ ELEV (the chute and the element weight have to be in first), so the DROP ALTITUDE is left as it is.')
	dropAltitudeFeet = carpDropAltitudeShown(elements)

	# 3/5, the weather, each entry as the manual defines it.
	if not entries['ALTIMETER SETTING']:
		qnh = helper.getMissionQnh() if hasattr(helper, 'getMissionQnh') else None
		if qnh:
			entries['ALTIMETER SETTING'] = f"{qnh['inHg']:.2f}"
			pushSeqCmd(0, '', '', f"Mission QNH from DCS: {entries['ALTIMETER SETTING']} inHg ({qnh['mb']:.0f} mb)")
		else:
			pushSeqCmd(0, '', '', 'DCS did not give the mission QNH: the altimeter setting on CARP INIT 3/5 is left as it is.')
	# The winds, as the direction they come from.  They are read now but the probe wind goes in first (see carpProbeWind); the real ones follow once CARP PROG has shown a release point with it.
	winds, windProblem = (CARP_NO_WIND, CARP_NO_WIND), None
	if useWind:
		measured = None
		if dropAltitudeFeet is not None and piElevationFeet is not None:
			measured = carpFallWinds(helper, piPosition, piElevationFeet, dropAltitudeFeet)
		if measured is None:
			windProblem = 'The mission wind could not be read, so the drop is set up for still air.'
		else:
			winds = measured
			pushSeqCmd(0, '', '', f'Wind over the PI (coming from): ALT W/V {winds[0]}, SFC W/V {winds[1]} for the average down to the ground')
	probeWind = carpProbeWind(winds)
	for field in ('ALT W/V', 'SFC W/V'):
		entries[field] = carpWindAsEntered(probeWind)
	if sat is not None and aircraftFeet is not None:
		if not entries['ALT TEMP'] and dropAltitudeFeet is not None:
			entries['ALT TEMP'] = str(temperatureAt(dropAltitudeFeet, sat, aircraftFeet))
		if not entries['SFC TEMP'] and piElevationFeet is not None:
			entries['SFC TEMP'] = str(temperatureAt(piElevationFeet, sat, aircraftFeet))
		pushSeqCmd(0, '', '', f"SAT {sat} C at {aircraftFeet:.0f} ft: ALT TEMP {entries['ALT TEMP'] or 'not entered'}, SFC TEMP {entries['SFC TEMP'] or 'not entered'}")
	pilot.press('PREV', 'PREV ... CARP INIT 3/5')
	yield from showing(3)
	for field in ('ALT W/V', 'SFC W/V', 'ALT TEMP', 'SFC TEMP', 'ALTIMETER SETTING'):
		if entries[field]:
			yield from enter(field)

	# Look every page over.  An entry the CNI still wants is drawn as empty boxes, and without all of them it has no release point: the aircraft gives no green light.
	elements = yield from showing(3)
	empty = {3: carpEmptyFields(elements)}
	advisories = {carpAdvisory(elements)}
	for page in (4, 5, 1, 2):
		pilot.press('NEXT', f'NEXT ... CARP INIT {page}/5')
		elements = yield from showing(page)
		empty[page] = carpEmptyFields(elements)
		advisories.add(carpAdvisory(elements))
	missing = [field for page in sorted(empty) for field in empty[page]]
	problems = [CARP_ADVISORIES[advisory] for advisory in sorted(advisories - {None})]
	if windProblem:
		problems.append(windProblem)
	if missing:
		pushSeqCmd(0, '', '', f"CARP INIT still has empty entries: {', '.join(missing)}")
		problems.insert(0, f"The CARP is not complete. Still empty: {', '.join(missing)}. No green light until they are entered.")

	# A change to the flight plan is provisional (MOD in the title) until EXEC.
	if carpInitPage(elements)[0].startswith('MOD'):
		pilot.press('EXEC', 'EXEC ... activate the CARP')
		shown = carpInitPage((yield from pilot.read()))
		if shown and shown[0].startswith('MOD'):
			raise RuntimeError('EXEC did not activate the CARP: the CNI still shows it as a modification.')

	# CARP PROG 1/2 shows where the CNI has put the release point, short (SH) or long (LG) of the PI, and L2 there switches WINDS between SEN (sensed) and ENT (entered).
	# The release point has to come from the winds entered, so WINDS has to be at ENT.  Which of the two it is at is told by what the release point does
	# when the probe wind is swapped for the real ones: it moves only if the entered winds are in use.
	def releasePoint(prog):
		placed = re.search(r'\d+(?:SH|LG)/\w*', ';'.join(prog[ordinal] for ordinal in sorted(prog)))
		return placed[0] if placed else None

	pilot.press('SELECT_12', 'CARP INIT R6 ... CARP PROG>')
	withProbe = releasePoint((yield from pilot.read(0.6)))
	pilot.press('MSN', 'MSN ... MISSIONS')
	pilot.press('SELECT_8', 'MISSIONS R2 ... CARP INIT>', 0.4)
	yield from showing(1)
	pilot.press('NEXT', 'NEXT ... CARP INIT 2/5')
	pilot.press('NEXT', 'NEXT ... CARP INIT 3/5')
	yield from showing(3)
	for field, wind in zip(('ALT W/V', 'SFC W/V'), winds):
		entries[field] = carpWindAsEntered(wind)
		yield from enter(field)
	elements = yield from showing(3)
	if carpInitPage(elements)[0].startswith('MOD'):
		pilot.press('EXEC', 'EXEC ... activate the winds')
		shown = carpInitPage((yield from pilot.read()))
		if shown and shown[0].startswith('MOD'):
			raise RuntimeError(f'EXEC did not activate the CARP winds: CARP INIT 3/5 may still hold the probe wind {carpWindAsEntered(probeWind)}.')
	pilot.press('SELECT_12', 'CARP INIT R6 ... CARP PROG>')
	prog = yield from pilot.read(0.6)
	withWinds = releasePoint(prog)
	if withProbe is None or withWinds is None:
		if not missing:
			problems.append('CARP PROG shows no release point. Check that winds is set to entered there.')
	elif withWinds == withProbe:
		# Changing the entered wind changed nothing: the CNI is working from its sensed wind.
		pilot.press('SELECT_2', 'CARP PROG L2 ... WINDS to ENT')
		prog = yield from pilot.read(0.6)
		if any(value.startswith('MOD') for value in prog.values()):
			pilot.press('EXEC', 'EXEC ... activate the change')
		withWinds = releasePoint(prog)
		pushSeqCmd(0, '', '', f"CARP PROG: WINDS switched to ENT.  Release point {withProbe} with the sensed wind, {withWinds or 'not shown'} with ALT W/V {winds[0]}, SFC W/V {winds[1]}")
	else:
		pushSeqCmd(0, '', '', f'CARP PROG: WINDS already at ENT.  Release point {withWinds} with ALT W/V {winds[0]}, SFC W/V {winds[1]} ({withProbe} with the probe wind {probeWind})')
		# A wind from behind carries the load on, so its release point has to be further short of the PI than with a probe wind that carries it on less, and the other way round.
		tailwind = tailwindKnots(winds, course) - tailwindKnots([probeWind], course) if course is not None else 0
		shorts = releaseShortYards(withWinds), releaseShortYards(withProbe)
		if abs(tailwind) >= 5 and None not in shorts and (shorts[0] > shorts[1]) != (tailwind > 0):
			problems.append('The C N I moved the release point the wrong way for the wind. Do not trust this drop.')

	if vars.get('release') != 'auto':
		pushSeqCmd(dt, 'scriptSpeech', ' '.join(problems) or 'CARP set up. Check the CARP pages, then run the drop checklist.')
		return seq

	# From here the module's own AIRDROP checklist is worked through, with COMPUTER DROP at AUTO so that, as the manual has it,
	# "the CNI-MU automatically selects the JUMP lights and energizes the extraction release upon reaching the computed GREEN LIGHT point".
	# Drop Preparation: cabin depressurized, AUX pump on, red light on.  The CAUTION button switches the red light over each time it is pressed, so it is only pressed if the light is off.
	redLightOn = cautionLightOn(helper)
	pushSeqCmd(dt, 'PLANE_ATM.cmd_3012', 4) # Pressurization Mode knob ... AUX VENT, 0 = CONST ALT, 1 = MAN, 2 = AUTO, 3 = NO PRESS, 4 = AUX VENT
	pushSeqCmd(dt, 'HYDRAULICS.aux_pump', 1) # AUX PUMP switch ... ON: it powers the ramp and cargo door
	if redLightOn is not True:
		pushSeqCmd(dt, 'MECH_INTERFACE.airdrop_caution', 1, 'CAUTION ... press: red light on') # The JUMP light won't work unless CAUTION is on first.
		pushSeqCmd(0.3, 'MECH_INTERFACE.airdrop_caution', 0)
	pushSeqCmd(dt, 'MECH_INTERFACE.computer_drop', 2, 'COMPUTER DROP switch ... AUTO') # 0 = MAN, 1 = AD-MAN/TJ-AUTO (middle), 2 = AUTO
	pushSeqCmd(dt, 'scriptSpeech', ' '.join(problems) or 'CARP set up. Computer drop auto. Fly the run in, and stay in the cockpit.')

	# Run-In and Release Point, followed through the CNI's own messages (SLOWDOWN, x MIN UNTIL CARP, GREEN LIGHT, RED LIGHT), which need the cockpit view to be read.
	# Each one is cleared with CLR once acted on, so the next can show.  The ramp and door open at SLOWDOWN, or at the first later message if that one was missed, and nothing closes before RED LIGHT.
	rampOpenedAt = None
	rampReleased = False
	deviationSaid = False
	missedReads = 0
	while True:
		pushSeqCmd(2.0, '', '', '')
		yield # Wait, then see what the CNI says.
		shown = cniElements(helper.read(CNI_ELEMENTS, default=''))
		message = carpMessage(shown)
		if message is None and shown and shown[max(shown)] in CNI_OTHER_MESSAGES:
			# The CNI shows one message at a time: another one left standing (seen in game: RESET ALT SEL? through a whole run in) keeps SLOWDOWN and the light calls from ever showing.
			pilot.press('CLR', f'CLR ... clear CNI message ({shown[max(shown)]})', 0)
		modelTime = helper.read('telemetry/LoGetModelTime', default=None)
		if modelTime is None:
			missedReads += 1
			if missedReads >= 20:
				raise RuntimeError('DCS stopped answering, so the run in is no longer being followed.  COMPUTER DROP is still at AUTO; open and close the ramp by hand.')
			continue
		missedReads = 0
		if rampOpenedAt is not None and not rampReleased and modelTime - rampOpenedAt >= CARP_RAMP_HOLD:
			pushSeqCmd(0, 'MECH_INTERFACE.ramp_ctrl', 1, 'RAMP/DOOR switch ... OFF')
			rampReleased = True
		if message is None:
			continue
		if message != 'red' and rampOpenedAt is None:
			pushSeqCmd(0, 'MECH_INTERFACE.ramp_ctrl', 2, 'RAMP/DOOR switch ... hold OPEN') # 0 = CLOSE, 1 = OFF, 2 = OPEN
			# The load leaves by its own weight once the green light unlocks it: the checklist's note is "CDS are dropped at 7.0 FPA with flaps almost up".  Seen in game (2026-12-22): at 4 deg pitch the crates stayed in the bay, at about 14 deg they rolled out.
			pushSeqCmd(0, 'scriptSpeech', ('Slowdown. ' if message == 'slowdown' else '') + 'Opening ramp and door. At the green light climb with the flight path marker seven degrees up, flaps almost up, until the load is out.')
			rampOpenedAt = modelTime
		elif message == 'green':
			pushSeqCmd(0, 'scriptSpeech', 'Green light.' if modelTime - rampOpenedAt >= CARP_RAMP_TRAVEL else 'Green light. Ramp and door were still opening.')
		elif message == 'deviation' and not deviationSaid:
			pushSeqCmd(0, 'scriptSpeech', 'CARP deviation. No green light until back on course and altitude.')
			deviationSaid = True
		pilot.press('CLR', f'CLR ... clear CNI message ({message})', 0)
		if message == 'red':
			break

	# Completion of Drop, in the checklist's order: doors closed, COMPUTER DROP MAN, red light off, AUX pump off, cabin pressure set.
	pushSeqCmd(0, 'scriptSpeech', 'Red light.')
	pushSeqCmd(CARP_CLEAR_TIME, 'scriptSpeech', 'Closing ramp and door.')
	pushSeqCmd(dt, 'MECH_INTERFACE.ramp_ctrl', 0, 'RAMP/DOOR switch ... hold CLOSE') # 0 = CLOSE, 1 = OFF, 2 = OPEN.  Coming from OPEN this also ends that hold.
	pushSeqCmd(CARP_RAMP_HOLD, 'MECH_INTERFACE.ramp_ctrl', 1, 'RAMP/DOOR switch ... OFF')
	pushSeqCmd(dt, 'MECH_INTERFACE.computer_drop', 0, 'COMPUTER DROP switch ... MAN')
	yield # Do all that, then see whether the red light is still on (at AUTO the aircraft selects it itself at the red light).
	if cautionLightOn(helper) is not False:
		pushSeqCmd(dt, 'MECH_INTERFACE.airdrop_caution', 1, 'CAUTION ... press: red light off')
		pushSeqCmd(0.3, 'MECH_INTERFACE.airdrop_caution', 0)
	pushSeqCmd(dt, 'HYDRAULICS.aux_pump', 0) # AUX PUMP switch ... OFF
	pushSeqCmd(dt, 'PLANE_ATM.cmd_3012', 2) # Pressurization Mode knob ... AUTO
	pushSeqCmd(dt, 'scriptSpeech', 'Ramp and door closed. Airdrop complete. Confirm the drop on CARP PROG page two.')

	return seq


###############################################################################
###############################################################################
# BSC JAMMER (2026-12-22, asked for by the user).  Works the jammer of the BSC servers' EWS script with their own radio menu.  The same code is in C-130J.py and EA-18G.py.
# It only presses menu items the server offers: the EA-18G gets the EWS Jammer menu when it spawns, the C-130J once its EWS kit is fitted by hand (F10 > Mission Equipment > Arm EWS jammer).
# The menu layout is from the user's screenshots of a C-130J on BSC Syria.  Keys from EWS Jammer down:
BSC_JAMMER_KEYS = {
	'power': {'low': (2, 2, 1), 'norm': (2, 2, 2), 'high': (2, 2, 3)}, # PRIORITIES > POWER
	'targets': {'2': (2, 4, 1), '4': (2, 4, 2), '6': (2, 4, 3), '9': (2, 4, 4), '12': (2, 4, 5)}, # PRIORITIES > MAX TARGETS
	'direction': {'auto': (2, 5, 1), 'forward': (2, 5, 2), 'left': (2, 5, 3), 'right': (2, 5, 4), 'aft': (2, 5, 5)}, # PRIORITIES > DIRECTION BIAS
	'action': {'on': (1, 1), 'off': (1, 2)}, # JMRS > XMIT, OFF
}


def BscJammer(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3

	pushSeqCmd = helper.makePushSeqCmd(seq)

	action = vars.get('action')
	ewsKey = int(vars.get('ewsKey') or 7)
	pushSeqCmd(0, '', '', 'Running BSC Jammer sequence')

	done = []
	# OFF goes first so it is quick; ON goes last, once the settings are in.
	for setting in (('action', 'power', 'targets', 'direction') if action == 'off' else ('power', 'targets', 'direction', 'action')):
		choice = vars.get(setting) or 'leave'
		keys = BSC_JAMMER_KEYS[setting].get(choice)
		if keys is None:
			continue
		# The menu closes after every item picked, so it is opened again for each one.  F12 first closes a menu left open, which the toggle would otherwise close instead of open.
		pushSeqCmd(dt, 'scriptSimCommand', 'ICommandMenuItem12') # F12 Exit
		pushSeqCmd(dt, 'scriptSimCommand', 'iCommandToggleCommandMenu', f'BSC jammer {setting} {choice.upper()} ... open radio menu') # Communication menu, the \\ key
		for key in (10, ewsKey, *keys):
			pushSeqCmd(dt, 'scriptSimCommand', f'ICommandMenuItem{key}')
		done.append({'action': f'jammer {choice}', 'power': f'power {choice}', 'targets': f'{choice} targets', 'direction': f'direction {choice}'}[setting])

	pushSeqCmd(dt, 'scriptSpeech', f'{", ".join(done).capitalize()} selected. Check jammer status.' if done else 'Nothing to change. Pick a jammer setting first.')

	return seq


###############################################################################
###############################################################################
# BSC CRATES (2026-12-22, asked for by the user).  Spawns crates on the BSC servers with their own radio menu, F10 > F3 Logistics > F1 Crates, one menu pick per crate (see BscJammer for how the menu is worked).
# On the ground only: without the Logistics menu F3 is Command & Control, where a pick can spend CMD tokens.  Loading the crates is left to the C-130J's own tablet.
def BscCrates(config, vars, helper, *args, **kwargs):
	seq = []
	dt = 0.3

	pushSeqCmd = helper.makePushSeqCmd(seq)

	crates = [] # one entry per crate
	for number in ('1', '2', '3'):
		crate = vars.get('crate' + number)
		if crate in BSC_CRATES:
			crates += [BSC_CRATES[crate]] * int(vars.get('count' + number) or 1)
	if not crates:
		pushSeqCmd(0, 'scriptSpeech', 'No crate selected.')
		return seq

	height = helper.read('telemetry/LoGetAltitudeAboveGroundLevel', default=None) # m
	if height is None or height > 15:
		pushSeqCmd(0, 'scriptSpeech', 'Crates not spawned. ' + ('D C S did not report the height.' if height is None else 'Land in a friendly zone first.'))
		return seq

	total = sum(cost for name, cost, keys in crates)
	pushSeqCmd(0, 'scriptSpeech', f'Spawning {len(crates)} crate{"" if len(crates) == 1 else "s"} for {total} supplies.')
	for number, (name, cost, keys) in enumerate(crates, 1):
		pushSeqCmd(dt, 'scriptSimCommand', 'ICommandMenuItem12') # F12 Exit
		pushSeqCmd(dt, 'scriptSimCommand', 'iCommandToggleCommandMenu', f'Crate {number} of {len(crates)}: {name} ({cost})') # Communication menu
		for key in (10, 3, 1, *keys):
			pushSeqCmd(dt, 'scriptSimCommand', f'ICommandMenuItem{key}')
		pushSeqCmd(2, '', '', '') # let the server place it before the next one
	pushSeqCmd(0, 'scriptSpeech', 'Crates requested. Load them with the tablet.')

	return seq
