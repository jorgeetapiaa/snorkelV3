const express = require('express');
const validate = require('../middleware/validate');
const { previewQuerySchema } = require('../validators/recommendationValidator');
const recommendationController = require('../controllers/recommendationController');

const router = express.Router();

router.get('/preview', validate(previewQuerySchema, 'query'), recommendationController.previewRecommendations);

module.exports = router;
