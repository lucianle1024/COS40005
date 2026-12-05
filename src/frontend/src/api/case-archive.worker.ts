import SevenZip from '7z-wasm';

type ArchiveRequest = { archive: ArrayBuffer; password: string; evidenceFile: string };
type WorkerScope = {
  onmessage: ((event: MessageEvent<ArchiveRequest>) => void) | null;
  postMessage: (message: { data?: ArrayBuffer; error?: string }, transfer?: Transferable[]) => void;
};

const workerScope = self as unknown as WorkerScope;

workerScope.onmessage = async (event) => {
  try {
    const sevenZip = await SevenZip({ print: () => undefined, printErr: () => undefined });
    sevenZip.FS.writeFile('/case-data.7z', new Uint8Array(event.data.archive));
    sevenZip.callMain([
      'x',
      '-y',
      `-p${event.data.password}`,
      '-o/extracted',
      '/case-data.7z',
      event.data.evidenceFile,
    ]);
    const evidence = sevenZip.FS.readFile(`/extracted/${event.data.evidenceFile}`);
    const data = evidence.buffer.slice(
      evidence.byteOffset,
      evidence.byteOffset + evidence.byteLength,
    ) as ArrayBuffer;
    workerScope.postMessage({ data }, [data]);
  } catch {
    workerScope.postMessage({
      error: 'The archive could not be decrypted or its case evidence file is missing.',
    });
  }
};
