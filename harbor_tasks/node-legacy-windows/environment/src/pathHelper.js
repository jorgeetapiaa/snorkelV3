/**
 * cross-platform path helper
 */
module.exports = {
    toSystemPath: function (p) {
        return p.replace(/\//g, '\\');
    }
};
