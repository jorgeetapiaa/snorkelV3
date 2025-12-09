const core = require('@monorepo/core');

console.log(core.greet('API'));

module.exports = {
    run: () => core.add(1, 2)
};
