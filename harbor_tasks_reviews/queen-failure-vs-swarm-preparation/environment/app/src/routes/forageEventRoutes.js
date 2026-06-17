const express = require('express');
const validate = require('../middleware/validate');
const { createForageEventSchema } = require('../validators/forageEventValidator');
const forageEventController = require('../controllers/forageEventController');

const router = express.Router();

router.route('/')
  .get(forageEventController.listForageEvents)
  .post(validate(createForageEventSchema), forageEventController.createForageEvent);

module.exports = router;
