#!/usr/bin/env node

/**
 * Intentionally leaky Node.js module that processes streamed JSON events.
 * Contains multiple memory leak patterns:
 * - Unbounded global cache
 * - Orphaned event listeners
 * - Uncleared timers
 * - Buffering entire input
 * - Retaining large object references
 */

const fs = require('fs');
const { EventEmitter } = require('events');

// LEAK PATTERN 1: Unbounded global cache that never evicts
const globalCache = {};

// LEAK PATTERN 2: Event emitter with listeners that accumulate
const eventEmitter = new EventEmitter();

// LEAK PATTERN 3: Array that retains all parsed objects
const allParsedObjects = [];

// LEAK PATTERN 4: Large closure that retains references
function createLeakyClosure() {
  const largeObject = {
    data: new Array(1000).fill(0).map((_, i) => ({ id: i, value: Math.random() })),
    metadata: { timestamp: Date.now(), processed: 0 }
  };
  
  // This closure retains largeObject forever
  return function processItem(item) {
    largeObject.metadata.processed++;
    return {
      id: item.id || Math.random(),
      processed: largeObject.metadata.processed,
      data: largeObject.data.length // Retains reference to largeObject
    };
  };
}

const leakyProcessor = createLeakyClosure();

// LEAK PATTERN 5: Timer that's never cleared
let timerId = setInterval(() => {
  // Periodic check that does nothing useful but keeps timer alive
  if (Math.random() > 0.99) {
    eventEmitter.emit('tick', Date.now());
  }
}, 50);

// LEAK PATTERN 6: Event listener that accumulates
eventEmitter.on('tick', (timestamp) => {
  // Listener that retains closure over timestamp
  allParsedObjects.push({ type: 'tick', ts: timestamp });
});

// Main processing function
function processInput(inputFile) {
  try {
    // LEAK PATTERN 7: Read entire file into memory instead of streaming
    const fileContent = fs.readFileSync(inputFile, 'utf8');
    
    // Parse as JSON array or NDJSON
    let events = [];
    try {
      events = JSON.parse(fileContent);
      if (!Array.isArray(events)) {
        events = [events];
      }
    } catch (e) {
      // Try NDJSON
      events = fileContent.trim().split('\n')
        .filter(line => line.trim())
        .map(line => {
          try {
            return JSON.parse(line);
          } catch (e) {
            throw new Error(`Invalid JSON line: ${line}`);
          }
        });
    }

    // Process each event - LEAK PATTERN: storing all parsed objects
    const summary = {
      total: 0,
      processed: 0,
      errors: 0,
      cacheSize: 0,
      byType: {}
    };

    events.forEach((event, index) => {
      summary.total++;
      
      // Store in unbounded cache
      const cacheKey = `${event.type || 'unknown'}_${index}`;
      globalCache[cacheKey] = {
        event: event,
        processed: leakyProcessor(event),
        timestamp: Date.now(),
        index: index
      };
      
      // Store parsed object
      allParsedObjects.push(event);
      
      // Accumulate stats
      const eventType = event.type || 'unknown';
      summary.byType[eventType] = (summary.byType[eventType] || 0) + 1;
      summary.processed++;
    });

    summary.cacheSize = Object.keys(globalCache).length;

    // Output canonical JSON summary
    console.log(JSON.stringify(summary, null, 0));
    
    return 0;
  } catch (error) {
    console.error(`Error: ${error.message}`);
    return 1;
  }
}

// CLI entry point
if (require.main === module) {
  const args = process.argv.slice(2);
  if (args.length !== 1) {
    console.error('Usage: node module_leaky.js <input-file>');
    process.exit(1);
  }
  
  const exitCode = processInput(args[0]);
  process.exit(exitCode);
}

module.exports = { processInput };

