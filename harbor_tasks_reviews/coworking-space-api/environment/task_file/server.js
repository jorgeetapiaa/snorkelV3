'use strict';

const app = require('./app');
const { PORT } = require('./config');

app.listen(PORT, () => {
  console.log(`Coworking Space API running on port ${PORT}`);
});
