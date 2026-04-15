'use strict';

module.exports = {
  PORT: parseInt(process.env.PORT) || 3000,
  DB_PATH: process.env.DB_PATH || '/app/data/coworking.db',
};
