// Decompile explicitly selected ARM functions into a reproducible UTF-8 file.
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.charset.StandardCharsets;

public class DecompileArmToFile extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 2) throw new IllegalArgumentException("usage: OUTPUT ADDRESS [ADDRESS...]");
        DecompInterface decomp = new DecompInterface();
        decomp.openProgram(currentProgram);
        StringBuilder out = new StringBuilder();
        for (int i = 1; i < args.length; i++) {
            Address address = toAddr(Long.decode(args[i]));
            Function fn = currentProgram.getFunctionManager().getFunctionAt(address);
            if (fn == null) {
                out.append("NO_FUNCTION ").append(address).append('\n');
                continue;
            }
            DecompileResults result = decomp.decompileFunction(fn, 60, monitor);
            out.append("===== ").append(fn.getEntryPoint()).append(" ").append(fn.getName())
               .append(" completed=").append(result.decompileCompleted()).append(" =====\n");
            if (result.getDecompiledFunction() != null) out.append(result.getDecompiledFunction().getC()).append('\n');
        }
        decomp.dispose();
        Files.writeString(Path.of(args[0]), out.toString(), StandardCharsets.UTF_8);
        println("Wrote " + args.length + " arguments to " + args[0]);
    }
}
