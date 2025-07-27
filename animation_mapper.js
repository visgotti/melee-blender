const fs = require('fs');
const path = require('path');

// Function to extract animation name without the file extension
function getAnimationName(filename) {
    return filename.replace('_figatree.anim', '').replace('_figatree.dat', '');
}

// Function to find all matches for a given animation type
function findAllMatches(animFiles, patterns) {
    const matches = [];
    
    for (const pattern of patterns) {
        const matchingFiles = animFiles.filter(file => {
            const animName = getAnimationName(file);
            return pattern.test(animName);
        });
        
        matchingFiles.forEach(file => {
            const animName = getAnimationName(file);
            if (!matches.includes(animName)) {
                matches.push(animName);
            }
        });
    }
    
    return matches;
}

// Function to organize multi-part animations - simplified since we're splitting start/loop/end explicitly
function organizeMultiPartAnimations(matches) {
    if (matches.length === 0) return [];
    if (matches.length === 1) return matches;
    
    // Just return sorted matches since we're handling start/loop/end splits in the mapping
    return matches.sort();
}

// Function to fill in missing variants and other fallbacks
function fillMissingSpecialVariants(characterAnimations) {
    // Handle fallbacks for forward/back variations
    const forwardBackPairs = [
        ['jump_f', 'jump_b'],
        ['double_jump_f', 'double_jump_b'],
        ['tech_roll_forward', 'tech_roll_back']
    ];
    
    for (const [forward, back] of forwardBackPairs) {
        const forwardAnims = characterAnimations[forward] || [];
        const backAnims = characterAnimations[back] || [];
        
        // If one exists but the other doesn't, copy it
        if (forwardAnims.length > 0 && backAnims.length === 0) {
            characterAnimations[back] = [...forwardAnims];
        } else if (backAnims.length > 0 && forwardAnims.length === 0) {
            characterAnimations[forward] = [...backAnims];
        }
    }
    
    // Handle quick/slow fallbacks - if only one exists, copy to the other
    const quickSlowPairs = [
        ['ledge_roll_quick', 'ledge_roll_slow'],
        ['ledge_jump_quick', 'ledge_jump_slow'],
        ['ledge_attack_quick', 'ledge_attack_slow'],
        ['ledge_climb_quick', 'ledge_climb_slow']
    ];
    
    for (const [quick, slow] of quickSlowPairs) {
        const quickAnims = characterAnimations[quick] || [];
        const slowAnims = characterAnimations[slow] || [];
        
        // If one exists but the other doesn't, copy it
        if (quickAnims.length > 0 && slowAnims.length === 0) {
            characterAnimations[slow] = [...quickAnims];
        } else if (slowAnims.length > 0 && quickAnims.length === 0) {
            characterAnimations[quick] = [...slowAnims];
        }
    }
}

// Animation mapping patterns - ordered by priority (most specific first)
const animationMappings = {
    // Basic movement
    "idle": [
        /ACTION_Wait1$/,
        /ACTION_Wait2$/,
        /ACTION_Wait/
    ],
    "walk_fast": [
        /ACTION_WalkFast$/
    ],
    "walk_middle": [
        /ACTION_WalkMiddle$/
    ],
    "walk_slow": [
        /ACTION_WalkSlow$/
    ],
    "dash": [
        /ACTION_Dash$/
    ],
    "run": [
        /ACTION_Run$/
    ],
    "jump_f": [
        /ACTION_JumpF$/
    ],
    "jump_b": [
        /ACTION_JumpB$/
    ],
    "double_jump_f": [
        /ACTION_JumpAerialF$/,
        /ACTION_JumpAerialF\d+$/
    ],
    "double_jump_b": [
        /ACTION_JumpAerialB$/,
        /ACTION_JumpAerialB\d+$/
    ],
    "crouch_start": [
        /ACTION_Squat$/
    ],
    "crouch_wait": [
        /ACTION_SquatWait$/,
        /ACTION_SquatWait1$/,
        /ACTION_SquatWait2$/
    ],
    "crouch_end": [
        /ACTION_SquatRv$/
    ],
    "shield_start": [
        /ACTION_GuardOn$/
    ],
    "shield_wait": [
        /ACTION_Guard$/
    ],
    "shield_end": [
        /ACTION_GuardOff$/
    ],
    "shield_break": [
        /ACTION_FuraFura$/
    ],
    "roll_forward": [
        /ACTION_EscapeF$/
    ],
    "roll_back": [
        /ACTION_EscapeB$/
    ],
    "spot_dodge": [
        /ACTION_EscapeN$/
    ],
    "air_dodge": [
        /ACTION_EscapeAir$/
    ],
    "landing": [
        /ACTION_Landing$/
    ],
    "fall": [
        /ACTION_Fall$/
    ],
    "fall_aerial": [
        /ACTION_FallAerial$/
    ],
    "ledge_roll_quick": [
        /ACTION_CliffEscapeQuick/
    ],
    "ledge_roll_slow": [
        /ACTION_CliffEscapeSlow/
    ],
    "ledge_jump_quick": [
        /ACTION_CliffJumpQuick/
    ],
    "ledge_jump_slow": [
        /ACTION_CliffJumpSlow/
    ],
    "ledge_attack_quick": [
        /ACTION_CliffAttackQuick/
    ],
    "ledge_attack_slow": [
        /ACTION_CliffAttackSlow/
    ],
    "ledge_climb_quick": [
        /ACTION_CliffClimbQuick/
    ],
    "ledge_climb_slow": [
        /ACTION_CliffClimbSlow/
    ],
    "tech": [
        /ACTION_Passive$/
    ],
    "tech_roll_forward": [
        /ACTION_PassiveStandF$/
    ],
    "tech_roll_back": [
        /ACTION_PassiveStandB$/
    ],
    "wall_tech": [
        /ACTION_PassiveWall$/
    ],
    "wall_misstech": [
        /ACTION_StopWall$/
    ],
    "wall_jump": [
        /ACTION_PassiveWallJump$/
    ],
    "getup_attack_down": [
        /ACTION_DownAttackD/
    ],
    "getup_attack_up": [
        /ACTION_DownAttackU/
    ],

    // Normals - Jab split into start/loop/end
    "jab_start": [
        /ACTION_Attack11$/
    ],
    "jab": [
        /ACTION_Attack12$/,
        /ACTION_Attack13$/,
        /ACTION_Attack100Start$/  // For characters like Mewtwo who go straight to rapid jab
    ],
    "jab_loop": [
        /ACTION_Attack100Loop$/
    ],
    "jab_end": [
        /ACTION_Attack100End$/,
        /ACTION_AttackEnd$/
    ],
    "forward_tilt": [
        /ACTION_AttackS3S$/,
        /ACTION_AttackS3(?!Hi|Lw)/
    ],
    "up_tilt": [
        /ACTION_AttackHi3$/
    ],
    "down_tilt": [
        /ACTION_AttackLw3$/
    ],
    "dash_attack": [
        /ACTION_AttackDash$/
    ],
    "forward_smash": [
        /ACTION_AttackS4S$/,
        /ACTION_AttackS4(?!Hi|Lw)/
    ],
    "up_smash": [
        /ACTION_AttackHi4$/
    ],
    "down_smash": [
        /ACTION_AttackLw4$/
    ],

    // Aerials
    "neutral_air": [
        /ACTION_AttackAirN$/
    ],
    "forward_air": [
        /ACTION_AttackAirF$/
    ],
    "back_air": [
        /ACTION_AttackAirB$/
    ],
    "up_air": [
        /ACTION_AttackAirHi$/
    ],
    "down_air": [
        /ACTION_AttackAirLw$/
    ],

    // Specials - Ground versions (split into start/loop/end)
    "neutral_special_start": [
        /ACTION_SpecialNStart$/,
        /ACTION_SpecialNStart[LR]$/
    ],
    "neutral_special": [
        /ACTION_SpecialN$/,
        /ACTION_SpecialN[LR]$/,
        /ACTION_SpecialN\d+$/
    ],
    "neutral_special_when_hit": [
        /ACTION_SpecialNHit$/
    ],
    "neutral_special_loop": [
        /ACTION_SpecialNLoop$/
    ],
    "neutral_special_end": [
        /ACTION_SpecialNEnd$/,
        /ACTION_SpecialNEnd[LR]$/
    ],
    "side_special_start": [
        /ACTION_SpecialSStart$/,
        /ACTION_SpecialSStart[LR]$/
    ],
    "side_special": [
        /ACTION_SpecialS$/,
        /ACTION_SpecialS\d+$/,
        /ACTION_SpecialS[LR]$/
    ],
    "side_special_when_hit": [
        /ACTION_SpecialSHit$/
    ],
    "side_special_loop": [
        /ACTION_SpecialSLoop$/
    ],
    "side_special_end": [
        /ACTION_SpecialSEnd$/,
        /ACTION_SpecialSEnd[LR]$/
    ],
    "up_special_start": [
        /ACTION_SpecialHiStart$/,
        /ACTION_SpecialHiStart[LR]$/
    ],
    "up_special": [
        /ACTION_SpecialHi$/,
        /ACTION_SpecialHiFall$/,
        /ACTION_SpecialHiBound$/,
        /ACTION_SpecialHiThrow$/,
        /ACTION_SpecialHi[LR]$/,
        /ACTION_SpecialHiThrow[LR]$/,
        /ACTION_SpecialHiThrow\d+$/,
        /ACTION_SpecialHi\d+$/
    ],
    "up_special_when_hit": [
        /ACTION_SpecialHiHit$/
    ],
    "up_special_hold": [
        /ACTION_SpecialHiHold$/
    ],
    "up_special_land": [
        /ACTION_SpecialHiLanding$/
    ],
    "up_special_loop": [
        /ACTION_SpecialHiLoop$/
    ],
    "up_special_end": [
        /ACTION_SpecialHiEnd$/,
        /ACTION_SpecialHiEnd[LR]$/
    ],
    "down_special_start": [
        /ACTION_SpecialLwStart$/,
        /ACTION_SpecialLwStart[LR]$/
    ],
    "down_special": [
        /ACTION_SpecialLw$/,
        /ACTION_SpecialLw[LR]$/,
        /ACTION_SpecialLw\d+$/
    ],
    "down_special_when_hit": [
        /ACTION_SpecialLwHit$/
    ],
    "down_special_hold": [
        /ACTION_SpecialLwHold$/
    ],
    "down_special_land": [
        /ACTION_SpecialLwLanding$/
    ],
    "down_special_loop": [
        /ACTION_SpecialLwLoop$/
    ],
    "down_special_end": [
        /ACTION_SpecialLwEnd$/,
        /ACTION_SpecialLwEnd[LR]$/
    ],

    // Specials - Air versions (split into start/loop/end)
    "neutral_special_air_start": [
        /ACTION_SpecialAirNStart$/,
        /ACTION_SpecialAirNStart[LR]$/
    ],
    "neutral_special_air": [
        /ACTION_SpecialAirN$/,
        /ACTION_SpecialAirN[LR]$/,
        /ACTION_SpecialAirN\d+$/
    ],
    "neutral_special_air_when_hit": [
        /ACTION_SpecialAirNHit$/
    ],
    "neutral_special_air_loop": [
        /ACTION_SpecialAirNLoop$/
    ],
    "neutral_special_air_end": [
        /ACTION_SpecialAirNEnd$/,
        /ACTION_SpecialAirNEnd[LR]$/
    ],
    "side_special_air_start": [
        /ACTION_SpecialAirSStart$/,
        /ACTION_SpecialAirSStart[LR]$/
    ],
    "side_special_air": [
        /ACTION_SpecialAirS$/,
        /ACTION_SpecialAirS\d+$/,
        /ACTION_SpecialAirS[LR]$/
    ],
    "side_special_air_when_hit": [
        /ACTION_SpecialAirSHit$/
    ],
    "side_special_air_loop": [
        /ACTION_SpecialAirSLoop$/
    ],
    "side_special_air_end": [
        /ACTION_SpecialAirSEnd$/,
        /ACTION_SpecialAirSEnd[LR]$/
    ],
    "up_special_air_start": [
        /ACTION_SpecialAirHiStart$/,
        /ACTION_SpecialAirHiStart[LR]$/
    ],
    "up_special_air": [
        /ACTION_SpecialAirHi$/,
        /ACTION_SpecialAirHiThrow$/,
        /ACTION_SpecialAirHi[LR]$/,
        /ACTION_SpecialAirHiThrow[LR]$/,
        /ACTION_SpecialAirHiThrow\d+$/,
        /ACTION_SpecialAirHi\d+$/
    ],
    "up_special_air_when_hit": [
        /ACTION_SpecialAirHiHit$/
    ],
    "up_special_air_hold": [
        /ACTION_SpecialHiHoldAir$/
    ],
    "up_special_air_loop": [
        /ACTION_SpecialAirHiLoop$/
    ],
    "up_special_air_end": [
        /ACTION_SpecialAirHiEnd$/,
        /ACTION_SpecialAirHiEnd[LR]$/
    ],
    "down_special_air_start": [
        /ACTION_SpecialAirLwStart$/,
        /ACTION_SpecialAirLwStart[LR]$/
    ],
    "down_special_air": [
        /ACTION_SpecialAirLw$/,
        /ACTION_SpecialAirLw[LR]$/,
        /ACTION_SpecialAirLw\d+$/
    ],
    "down_special_air_when_hit": [
        /ACTION_SpecialAirLwHit$/
    ],
    "down_special_air_hold": [
        /ACTION_SpecialAirLwHold$/
    ],
    "down_special_catch": [
        /ACTION_SpecialLwCatch$/,
        /ACTION_SpecialAirLwCatch$/
    ],
    "down_special_shoot": [
        /ACTION_SpecialLwShoot$/,
        /ACTION_SpecialAirLwShoot$/
    ],
    "down_special_air_loop": [
        /ACTION_SpecialAirLwLoop$/
    ],
    "down_special_air_end": [
        /ACTION_SpecialAirLwEnd$/,
        /ACTION_SpecialAirLwEnd[LR]$/
    ],

    // Grabs and throws
    "grab": [
        /ACTION_Catch$/
    ],
    "grab_when_hit": [
        /ACTION_CatchHit$/,
        /ACTION_AirCatchHit$/
    ],
    "pummel": [
        /ACTION_CatchAttack$/
    ],
    "forward_throw": [
        /ACTION_ThrowF$/
    ],
    "back_throw": [
        /ACTION_ThrowB$/
    ],
    "up_throw": [
        /ACTION_ThrowHi$/
    ],
    "down_throw": [
        /ACTION_ThrowLw$/
    ],

    // Misc
    "taunt": [
        /ACTION_Appeal/
    ],
    "ledge_grab": [
        /ACTION_CliffCatch$/
    ],
    "ledge_drop": [
        /ACTION_CliffWait$/,
        /ACTION_CliffWait\d+$/
    ],
    "respawn": [
        /ACTION_Entry$/
    ],
    "death": [
        /ACTION_DamageFly/,
        /ACTION_DamageFall$/
    ],
    "hitstun": [
        /ACTION_Damage(?!N\d|Hi\d|Lw\d|Air\d|Fly|Fall)/
    ],
    "stunned": [
        /ACTION_FuraSleep/
    ],

    // Movement - Turn animations
    "turn": [
        /ACTION_Turn$/
    ],
    "turn_run": [
        /ACTION_TurnRun$/
    ],

    // Damage/Hitstun variations - by direction and intensity
    "hitstun_neutral_light": [
        /ACTION_DamageN1$/
    ],
    "hitstun_neutral_medium": [
        /ACTION_DamageN2$/
    ],
    "hitstun_neutral_heavy": [
        /ACTION_DamageN3$/
    ],
    "hitstun_upward_light": [
        /ACTION_DamageHi1$/
    ],
    "hitstun_upward_medium": [
        /ACTION_DamageHi2$/
    ],
    "hitstun_upward_heavy": [
        /ACTION_DamageHi3$/
    ],
    "hitstun_downward_light": [
        /ACTION_DamageLw1$/
    ],
    "hitstun_downward_medium": [
        /ACTION_DamageLw2$/
    ],
    "hitstun_downward_heavy": [
        /ACTION_DamageLw3$/
    ],
    "hitstun_air_light": [
        /ACTION_DamageAir1$/
    ],
    "hitstun_air_medium": [
        /ACTION_DamageAir2$/
    ],
    "hitstun_air_heavy": [
        /ACTION_DamageAir3$/
    ],
    "hitstun_capture_upward": [
        /ACTION_CaptureDamageHi$/
    ],
    "hitstun_capture_downward": [
        /ACTION_CaptureDamageLw$/
    ],
    "hitstun_guard": [
        /ACTION_GuardDamage$/
    ],
    "hitstun_wall": [
        /ACTION_WallDamage$/
    ],
    "hitstun_item_screw": [
        /ACTION_ItemScrewDamage$/
    ],

    // Knockdown states - separated by action type
    "knockdown_up_start": [
        /ACTION_DownWaitU$/
    ],
    "knockdown_up_damage": [
        /ACTION_DownDamageU$/
    ],
    "knockdown_down_start": [
        /ACTION_DownWaitD$/
    ],
    "knockdown_down_damage": [
        /ACTION_DownDamageD$/
    ],
    "getup_neutral_up": [
        /ACTION_DownStandU$/
    ],
    "getup_neutral_down": [
        /ACTION_DownStandD$/
    ],
    "getup_roll_forward_up": [
        /ACTION_DownFowardU$/
    ],
    "getup_roll_forward_down": [
        /ACTION_DownFowardD$/
    ],
    "getup_roll_back_up": [
        /ACTION_DownBackU$/
    ],
    "getup_roll_back_down": [
        /ACTION_DownBackD$/
    ],
    "tech_in_place_up": [
        /ACTION_DownSpotU$/
    ],
    "tech_in_place_down": [
        /ACTION_DownSpotD$/
    ],
    "tech_bounce_up": [
        /ACTION_DownBoundU$/
    ],
    "tech_bounce_down": [
        /ACTION_DownBoundD$/
    ],

    // Knockback/Launch states
    "knockback_high": [
        /ACTION_DamageFlyHi$/
    ],
    "knockback_low": [
        /ACTION_DamageFlyLw$/
    ],
    "knockback_horizontal": [
        /ACTION_DamageFlyN$/
    ],
    "knockback_tumble": [
        /ACTION_DamageFlyRoll$/
    ],
    "knockback_upward": [
        /ACTION_DamageFlyTop$/
    ]
};

function processCharacter(characterPath, characterName) {
    const animationsPath = path.join(characterPath, 'animations');
    
    if (!fs.existsSync(animationsPath)) {
        console.log(`Warning: No animations folder found for ${characterName}`);
        return null;
    }

    const files = fs.readdirSync(animationsPath);
    const animFiles = files.filter(file => file.endsWith('_figatree.anim'));
    
    if (animFiles.length === 0) {
        console.log(`Warning: No animation files found for ${characterName}`);
        return null;
    }

    const characterAnimations = {};
    
    // Process each animation mapping
    for (const [godotAnimName, patterns] of Object.entries(animationMappings)) {
        const matches = findAllMatches(animFiles, patterns);
        if (matches.length > 0) {
            characterAnimations[godotAnimName] = organizeMultiPartAnimations(matches);
        } else {
            characterAnimations[godotAnimName] = [];
            // Removed individual warning logs - will be summarized later
        }
    }
    
    // Fill in missing air/ground special combinations
    fillMissingSpecialVariants(characterAnimations);
    
    return characterAnimations;
}

function main() {
    const exportPath = path.join(__dirname, 'hsd-export', 'exported');
    
    if (!fs.existsSync(exportPath)) {
        console.error('Error: hsd-export/exported directory not found!');
        process.exit(1);
    }

    const characters = fs.readdirSync(exportPath).filter(item => {
        const itemPath = path.join(exportPath, item);
        return fs.statSync(itemPath).isDirectory();
    });

    const results = {};
    const unresolvedAnimations = {};
    const failedCharacters = [];

    console.log('Processing characters...\n');

    for (const character of characters) {
        console.log(`Processing ${character}...`);
        const characterPath = path.join(exportPath, character);
        const animations = processCharacter(characterPath, character);
        
        if (animations) {
            results[character] = animations;
            
            // Track unresolved animations for this character
            const unresolved = Object.entries(animations)
                .filter(([, value]) => value.length === 0)
                .map(([key]) => key);
            
            if (unresolved.length > 0) {
                unresolvedAnimations[character] = unresolved;
            }
            
            console.log(`✓ Processed ${character} - found ${Object.values(animations).filter(v => v.length > 0).length} animations`);
        } else {
            failedCharacters.push(character);
            console.log(`✗ Failed to process ${character}`);
        }
    }

    // Write results to JSON file
    const outputPath = path.join(__dirname, 'character_animation_mappings.json');
    fs.writeFileSync(outputPath, JSON.stringify(results, null, 2));
    
    console.log(`\n✓ Animation mappings saved to: ${outputPath}`);
    
    // Generate summary
    console.log('\n=== SUMMARY ===');
    for (const [character, animations] of Object.entries(results)) {
        const foundCount = Object.values(animations).filter(v => v.length > 0).length;
        const totalCount = Object.keys(animationMappings).length;
        console.log(`${character}: ${foundCount}/${totalCount} animations mapped`);
    }

    // Log failed characters
    if (failedCharacters.length > 0) {
        console.log('\n=== FAILED CHARACTERS ===');
        failedCharacters.forEach(character => {
            console.log(`✗ ${character} - Could not process (missing animations folder or no .anim files)`);
        });
    }

    // Log unresolved animations
    if (Object.keys(unresolvedAnimations).length > 0) {
        console.log('\n=== UNRESOLVED ANIMATIONS ===');
        for (const [character, animations] of Object.entries(unresolvedAnimations)) {
            console.log(`\n${character}:`);
            animations.forEach(anim => {
                console.log(`  ✗ ${anim}`);
            });
        }
        
        // Generate count summary of most commonly missing animations
        const animationCounts = {};
        const animationCharacters = {};
        
        for (const [character, animations] of Object.entries(unresolvedAnimations)) {
            animations.forEach(anim => {
                animationCounts[anim] = (animationCounts[anim] || 0) + 1;
                if (!animationCharacters[anim]) {
                    animationCharacters[anim] = [];
                }
                animationCharacters[anim].push(character);
            });
        }
        
        const sortedMissing = Object.entries(animationCounts)
            .sort(([,a], [,b]) => b - a);
        
        console.log('\n=== MOST COMMONLY MISSING ANIMATIONS ===');
        sortedMissing.forEach(([anim, count]) => {
            const characters = animationCharacters[anim].join(', ');
            console.log(`${anim}: missing in ${count} character(s) (${characters})`);
        });
    }
}

// Run the script
main();
