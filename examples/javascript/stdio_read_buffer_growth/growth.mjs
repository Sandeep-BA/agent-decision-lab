// Exact copy and scan counts for three read buffers. Author: Sandeep Belgavi.
// A message of `size` bytes arrives in `chunk` byte pieces; its newline is the last byte.

export function counts(strategy, size, chunk, factor = 2) {
  if (![size, chunk].every(Number.isInteger) || size < 1 || chunk < 1) throw new Error('size and chunk must be positive integers');
  let length = 0, capacity = 0, copied = 0, scanned = 0, allocated = 0, allocations = 0, chunks = 0;
  while (length < size) {
    const add = Math.min(chunk, size - length);
    chunks++;
    if (strategy === 'concat') {
      // Buffer.concat([old, chunk]) allocates the sum and copies both; the first chunk is kept as it is.
      if (length > 0) { copied += length + add; allocated += length + add; allocations++; }
      length += add;
      scanned += length;                        // indexOf starts at byte 0 every time
    } else if (strategy === 'grow') {
      if (length + add > capacity) {
        capacity = Math.max(length + add, Math.floor(factor * length));
        allocated += capacity; allocations++;
        copied += length;
      }
      copied += add;
      length += add;
      scanned += add;                           // only the new bytes are searched
    } else if (strategy === 'list') {
      length += add;
      scanned += add;                           // keep the pieces, join once when the newline is here
    } else throw new Error('unknown strategy');
  }
  if (strategy === 'list' && chunks > 1) { copied += length; allocated += length; allocations++; }
  return { chunks, copied, scanned, allocated, allocations, copiesPerByte: copied / size };
}

if (process.argv[1]?.endsWith('growth.mjs')) {
  const KB = 1024, MB = 1024 * KB;
  console.log('size    chunks  strategy  copied MiB  scanned MiB  copies per byte');
  for (const mb of [1, 2, 4, 8]) for (const s of ['concat', 'grow', 'list']) {
    const c = counts(s, mb * MB, 64 * KB);
    console.log(`${String(mb).padStart(2)} MiB ${String(c.chunks).padStart(7)}  ${s.padEnd(8)} ${(c.copied / MB).toFixed(2).padStart(11)} ${(c.scanned / MB).toFixed(2).padStart(12)} ${c.copiesPerByte.toFixed(2).padStart(16)}`);
  }
}
