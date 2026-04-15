'use strict';

const express = require('express');
const database = require('./database');
const { router } = require('./handlers');
const { errorHandler } = require('./middleware');

const app = express();
app.use(express.json());

database.initDb();

app.use('/', router);
app.use(errorHandler);

module.exports = app;
