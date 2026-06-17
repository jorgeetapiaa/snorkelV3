const dotenv = require('dotenv');

dotenv.config();

const env = {
  nodeEnv: process.env.NODE_ENV || 'development',
  port: Number(process.env.PORT || 5000),
  mongoUri: process.env.MONGO_URI || 'mongodb://127.0.0.1:27017/apiary_colony_intervention_router',
  logLevel: process.env.LOG_LEVEL || 'dev'
};

module.exports = env;
