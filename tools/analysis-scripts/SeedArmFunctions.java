// Seed known Thumb entrypoints before Ghidra auto-analysis of relocated PSP ABL bodies.
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.lang.Register;
import java.math.BigInteger;

public class SeedArmFunctions extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 1) throw new IllegalArgumentException("usage: SeedArmFunctions ADDRESS [ADDRESS...]");
        for (String arg : args) {
            long raw = Long.decode(arg);
            Address entry = toAddr(raw & ~1L);
            Register tmode = currentProgram.getProgramContext().getRegister("TMode");
            if (tmode == null) throw new IllegalStateException("ARM TMode context register unavailable");
            currentProgram.getProgramContext().setValue(tmode, entry, entry, BigInteger.ONE);
            if (!disassemble(entry)) {
                println("Could not disassemble seed " + entry);
                continue;
            }
            Function fn = getFunctionAt(entry);
            if (fn == null) fn = createFunction(entry, null);
            println("Seeded " + entry + " as " + (fn == null ? "<no function>" : fn.getName()));
        }
    }
}
