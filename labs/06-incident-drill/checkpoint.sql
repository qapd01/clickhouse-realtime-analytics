-- Lab 06: Checkpoint
SELECT count() AS stuck_mutations FROM system.mutations WHERE is_done = 0;
