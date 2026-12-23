import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileOptions;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import java.io.PrintWriter;

/** Export decompiler output for firmware routines selected by address. */
public class DecompileXtensaTargets extends GhidraScript {
    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 2) throw new IllegalArgumentException("usage: output-path ADDRESS [ADDRESS ...]");
        DecompInterface decomp = new DecompInterface();
        DecompileOptions options = new DecompileOptions();
        decomp.setOptions(options);
        decomp.openProgram(currentProgram);
        try (PrintWriter out = new PrintWriter(args[0])) {
            for (int i = 1; i < args.length; i++) {
                Address address = toAddr(Long.decode(args[i]));
                Function function = getFunctionAt(address);
                if (function == null) function = getFunctionContaining(address);
                out.println("/* target " + address + "; function " + function + " */");
                if (function == null) { out.println("/* no function */\n"); continue; }
                DecompileResults result = decomp.decompileFunction(function, 60, monitor);
                if (result == null || !result.decompileCompleted()) {
                    out.println("/* decompile failed: " + (result == null ? "null result" : result.getErrorMessage()) + " */\n");
                } else {
                    out.println(result.getDecompiledFunction().getC());
                    out.println();
                }
            }
        } finally {
            decomp.dispose();
        }
        println("Exported decompiler output for " + (args.length - 1) + " targets");
    }
}
