/**
 * Manages read snapshots for MVCC isolation.
 */

export interface Snapshot {
  id: number;
  sequence: number;
}

export class SnapshotManager {
  private snapshots: Map<number, Snapshot> = new Map();
  private nextId = 1;

  create(sequence: number): Snapshot {
    const id = this.nextId++;
    const snap: Snapshot = { id, sequence };
    this.snapshots.set(id, snap);
    return snap;
  }

  release(id: number): boolean {
    return this.snapshots.delete(id);
  }

  get(id: number): Snapshot | undefined {
    return this.snapshots.get(id);
  }

  oldestSequence(): number {
    let oldest = Infinity;
    for (const snap of this.snapshots.values()) {
      if (snap.sequence < oldest) oldest = snap.sequence;
    }
    return oldest;
  }

  reset(): void {
    this.snapshots.clear();
    this.nextId = 1;
  }
}
