const express = require('express');
const validate = require('../middleware/validate');
const { createInterventionLogSchema } = require('../validators/interventionLogValidator');
const interventionLogController = require('../controllers/interventionLogController');

const router = express.Router();

router.route('/')
  .get(interventionLogController.listInterventionLogs)
  .post(validate(createInterventionLogSchema), interventionLogController.createInterventionLog);

module.exports = router;
