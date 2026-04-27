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

  create(_sequence: number): Snapshot {
    void this.snapshots;
    void this.nextId;
    throw new Error('not implemented');
  }

  release(_id: number): boolean {
    throw new Error('not implemented');
  }

  get(_id: number): Snapshot | undefined {
    throw new Error('not implemented');
  }

  oldestSequence(): number {
    throw new Error('not implemented');
  }

  reset(): void {
    this.snapshots.clear();
    this.nextId = 1;
  }
}
