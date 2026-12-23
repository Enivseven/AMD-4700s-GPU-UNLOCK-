// Decompile selected functions from an imported ARM program. Arguments are hex entry addresses.
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;

public class DecompileArmFunctions extends GhidraScript {
    @Override
    public void run() throws Exception {
        DecompInterface decomp = new DecompInterface();
        decomp.openProgram(currentProgram);
        for (String arg : getScriptArgs()) {
            Address address = toAddr(Long.parseLong(arg.replaceFirst("^0[xX]", ""), 16));
            Function fn = currentProgram.getFunctionManager().getFunctionAt(address);
            if (fn == null) {
                println("NO_FUNCTION " + address);
                continue;
            }
            DecompileResults result = decomp.decompileFunction(fn, 60, monitor);
            println("===== " + fn.getEntryPoint() + " " + fn.getName() + " completed=" + result.decompileCompleted() + " =====");
            if (result.getDecompiledFunction() != null) println(result.getDecompiledFunction().getC());
        }
        decomp.dispose();
    }
}
