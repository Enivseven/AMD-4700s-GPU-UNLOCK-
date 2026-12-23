// Read-only Ghidra helper to emit decompiler output for explicitly listed addresses.
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import java.io.FileWriter;
import java.io.PrintWriter;

public class DecompileFunctionsAt extends GhidraScript {
    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 2) throw new IllegalArgumentException("usage: DecompileFunctionsAt.java OUTPUT ADDRESS...");
        DecompInterface decomp = new DecompInterface();
        decomp.openProgram(currentProgram);
        try (PrintWriter out = new PrintWriter(new FileWriter(args[0]))) {
            for (int i = 1; i < args.length; i++) {
                long offset = Long.decode(args[i]);
                Function fn = getFunctionAt(toAddr(offset));
                if (fn == null) fn = createFunction(toAddr(offset), null);
                out.println("===== requested " + args[i] + " function=" + (fn == null ? "<none>" : fn.getEntryPoint()) + " name=" + (fn == null ? "<none>" : fn.getName()) + " =====");
                if (fn == null) continue;
                DecompileResults result = decomp.decompileFunction(fn, 60, monitor);
                if (result.getDecompiledFunction() == null) out.println("<decompile failed: " + result.getErrorMessage() + ">");
                else out.println(result.getDecompiledFunction().getC());
            }
        } finally {
            decomp.dispose();
        }
    }
}
