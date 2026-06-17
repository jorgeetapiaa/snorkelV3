const express = require('express');
const cors = require('cors');
const helmet = require('helmet');
const morgan = require('morgan');
const env = require('./config/env');
const apiaryRoutes = require('./routes/apiaryRoutes');
const hiveRoutes = require('./routes/hiveRoutes');
const inspectionRoutes = require('./routes/inspectionRoutes');
const forageEventRoutes = require('./routes/forageEventRoutes');
const interventionLogRoutes = require('./routes/interventionLogRoutes');
const recommendationRoutes = require('./routes/recommendationRoutes');
const notFound = require('./middleware/notFound');
const errorHandler = require('./middleware/errorHandler');

const app = express();

app.use(helmet());
app.use(cors());
app.use(express.json({ limit: '1mb' }));

if (env.nodeEnv !== 'test') {
  app.use(morgan(env.logLevel));
}

app.get('/health', (req, res) => {
  res.json({ status: 'ok', service: 'apiary-colony-intervention-router' });
});

app.use('/api/apiaries', apiaryRoutes);
app.use('/api/hives', hiveRoutes);
app.use('/api/inspections', inspectionRoutes);
app.use('/api/forage-events', forageEventRoutes);
app.use('/api/intervention-logs', interventionLogRoutes);
app.use('/api/recommendations', recommendationRoutes);

app.use(notFound);
app.use(errorHandler);

module.exports = app;
