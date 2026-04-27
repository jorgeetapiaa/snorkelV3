import express, { Request, Response, NextFunction } from 'express';
import { DB } from './db';

const app = express();
const db = new DB();

app.use(express.json());

// PUT /keys/:key
app.put('/keys/:key', async (req: Request, res: Response) => {
  const key = req.params.key;
  const body = req.body as Record<string, unknown>;

  if (Buffer.byteLength(key, 'utf8') > 1024) {
    return res.status(400).json({ error: 'key_too_large' });
  }

  if (
    body === null ||
    typeof body !== 'object' ||
    body.value === undefined ||
    typeof body.value !== 'string' ||
    (body.value as string).length === 0
  ) {
    return res.status(400).json({ error: 'invalid_value' });
  }

  const value = body.value as string;

  if (Buffer.byteLength(value, 'utf8') > 65536) {
    return res.status(400).json({ error: 'value_too_large' });
  }

  try {
    const seq = await db.put(key, value);
    return res.status(200).json({ ok: true, sequence: seq });
  } catch {
    return res.status(500).json({ error: 'internal_error' });
  }
});

// GET /keys/prefix/:prefix — must come before /keys/:key
app.get('/keys/prefix/:prefix', async (req: Request, res: Response) => {
  const prefix = req.params.prefix;
  const limitParam = req.query.limit as string | undefined;
  const reverse = req.query.reverse === 'true';
  const snapshotParam = req.query.snapshot as string | undefined;

  let limit = 100;
  if (limitParam !== undefined) {
    limit = parseInt(limitParam, 10);
    if (isNaN(limit) || limit < 0) limit = 0;
  }

  if (limit > 1000) {
    return res.status(400).json({ error: 'limit_too_large' });
  }

  let snapshotSeq: number | undefined;
  if (snapshotParam !== undefined) {
    const snap = await db.getSnapshot(parseInt(snapshotParam, 10));
    if (!snap) {
      return res.status(404).json({ error: 'snapshot_not_found' });
    }
    snapshotSeq = snap.sequence;
  }

  // Compute end for prefix: find next byte-level string after prefix
  let end: string | undefined;
  if (prefix.length > 0) {
    const prefixBuf = Buffer.from(prefix, 'utf8');
    const endBuf = Buffer.alloc(prefixBuf.length);
    prefixBuf.copy(endBuf);
    let i = endBuf.length - 1;
    while (i >= 0 && endBuf[i] === 0xff) i--;
    if (i >= 0) {
      endBuf[i]++;
      end = endBuf.slice(0, i + 1).toString('utf8');
    }
    // if all 0xff, end is undefined (no upper bound)
  }

  try {
    const entries = await db.scan({
      start: prefix,
      end,
      limit,
      reverse,
      snapshotId: snapshotSeq,
    });
    return res.status(200).json({ entries });
  } catch {
    return res.status(500).json({ error: 'internal_error' });
  }
});

// GET /keys/:key
app.get('/keys/:key', async (req: Request, res: Response) => {
  const key = req.params.key;
  const snapshotParam = req.query.snapshot as string | undefined;

  let snapshotSeq: number | undefined;
  if (snapshotParam !== undefined) {
    const snap = await db.getSnapshot(parseInt(snapshotParam, 10));
    if (!snap) {
      return res.status(404).json({ error: 'snapshot_not_found' });
    }
    snapshotSeq = snap.sequence;
  }

  try {
    const result = await db.get(key, snapshotSeq);
    if (result === null) {
      return res.status(404).json({ error: 'key_not_found' });
    }
    return res.status(200).json({ key, value: result.value, sequence: result.seq });
  } catch {
    return res.status(500).json({ error: 'internal_error' });
  }
});

// DELETE /keys/:key
app.delete('/keys/:key', async (req: Request, res: Response) => {
  const key = req.params.key;

  try {
    const seq = await db.delete(key);
    if (seq === null) {
      return res.status(404).json({ error: 'key_not_found' });
    }
    return res.status(200).json({ ok: true, sequence: seq });
  } catch {
    return res.status(500).json({ error: 'internal_error' });
  }
});

// GET /keys
app.get('/keys', async (req: Request, res: Response) => {
  const start = req.query.start as string | undefined;
  const end = req.query.end as string | undefined;
  const limitParam = req.query.limit as string | undefined;
  const reverse = req.query.reverse === 'true';
  const snapshotParam = req.query.snapshot as string | undefined;

  let limit = 100;
  if (limitParam !== undefined) {
    limit = parseInt(limitParam, 10);
    if (isNaN(limit) || limit < 0) limit = 0;
  }

  if (limit > 1000) {
    return res.status(400).json({ error: 'limit_too_large' });
  }

  let snapshotSeq: number | undefined;
  if (snapshotParam !== undefined) {
    const snap = await db.getSnapshot(parseInt(snapshotParam, 10));
    if (!snap) {
      return res.status(404).json({ error: 'snapshot_not_found' });
    }
    snapshotSeq = snap.sequence;
  }

  try {
    const entries = await db.scan({ start, end, limit, reverse, snapshotId: snapshotSeq });
    return res.status(200).json({ entries });
  } catch {
    return res.status(500).json({ error: 'internal_error' });
  }
});

// POST /snapshots
app.post('/snapshots', async (_req: Request, res: Response) => {
  try {
    const snap = await db.createSnapshot();
    return res.status(200).json(snap);
  } catch {
    return res.status(500).json({ error: 'internal_error' });
  }
});

// DELETE /snapshots/:id
app.delete('/snapshots/:id', async (req: Request, res: Response) => {
  const id = parseInt(req.params.id, 10);

  try {
    const ok = await db.releaseSnapshot(id);
    if (!ok) {
      return res.status(404).json({ error: 'snapshot_not_found' });
    }
    return res.status(200).json({ ok: true });
  } catch {
    return res.status(500).json({ error: 'internal_error' });
  }
});

// POST /admin/compact
app.post('/admin/compact', async (_req: Request, res: Response) => {
  try {
    const filesCompacted = await db.compact();
    return res.status(200).json({ ok: true, files_compacted: filesCompacted });
  } catch {
    return res.status(500).json({ error: 'internal_error' });
  }
});

// POST /admin/flush
app.post('/admin/flush', async (_req: Request, res: Response) => {
  try {
    await db.flush();
    return res.status(200).json({ ok: true });
  } catch {
    return res.status(500).json({ error: 'internal_error' });
  }
});

// POST /admin/reset
app.post('/admin/reset', async (_req: Request, res: Response) => {
  try {
    await db.reset();
    return res.status(200).json({ ok: true });
  } catch {
    return res.status(500).json({ error: 'internal_error' });
  }
});

// GET /stats
app.get('/stats', (_req: Request, res: Response) => {
  const stats = db.getStats();
  return res.status(200).json(stats);
});

// Error handler
app.use((_err: Error, _req: Request, res: Response, _next: NextFunction) => {
  return res.status(500).json({ error: 'internal_error' });
});

const PORT = 3000;

async function main() {
  await db.open();
  app.listen(PORT, () => {
    console.log(`LSM storage engine listening on port ${PORT}`);
  });
}

main().catch((err) => {
  console.error('Failed to start server:', err);
  process.exit(1);
});
