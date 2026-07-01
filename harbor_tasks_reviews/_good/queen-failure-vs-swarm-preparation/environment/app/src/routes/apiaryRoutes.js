const express = require('express');
const validate = require('../middleware/validate');
const { createApiarySchema } = require('../validators/apiaryValidator');
const apiaryController = require('../controllers/apiaryController');

const router = express.Router();

router.route('/')
  .get(apiaryController.listApiaries)
  .post(validate(createApiarySchema), apiaryController.createApiary);

module.exports = router;
