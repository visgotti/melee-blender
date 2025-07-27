const fs = require('fs');

// Read the generated mappings
const mappings = JSON.parse(fs.readFileSync('character_animation_mappings.json', 'utf8'));

// Create a simplified example with just Mario
const marioExample = {
    "Mario": mappings.Mario
};

// Write simplified example
fs.writeFileSync('mario_animation_example.json', JSON.stringify(marioExample, null, 2));

// Create a summary showing what animations are commonly missing
const animationTypes = Object.keys(mappings.Mario);
const missingStats = {};

animationTypes.forEach(animType => {
    missingStats[animType] = {
        missing: 0,
        characters: []
    };
});

Object.entries(mappings).forEach(([character, animations]) => {
    animationTypes.forEach(animType => {
        if (animations[animType] === null) {
            missingStats[animType].missing++;
            missingStats[animType].characters.push(character);
        }
    });
});

// Sort by most missing
const sortedMissing = Object.entries(missingStats)
    .sort(([,a], [,b]) => b.missing - a.missing)
    .filter(([,stats]) => stats.missing > 0);

console.log('\n=== ANIMATION MAPPING REPORT ===\n');

console.log('Most commonly missing animations:');
sortedMissing.forEach(([animType, stats]) => {
    console.log(`${animType}: missing in ${stats.missing} characters`);
    if (stats.missing <= 5) {
        console.log(`  - Characters: ${stats.characters.join(', ')}`);
    }
});

console.log('\n=== MARIO EXAMPLE (mario_animation_example.json) ===');
console.log('Here\'s what the mapping looks like for Mario:');
Object.entries(mappings.Mario).slice(0, 10).forEach(([godotName, meleeFile]) => {
    console.log(`  "${godotName}": "${meleeFile}"`);
});
console.log('  ... (and more)');

console.log('\n✓ Files generated:');
console.log('  - character_animation_mappings.json (complete mappings for all characters)');
console.log('  - mario_animation_example.json (Mario example)');
