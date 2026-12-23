import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;

public class DumpXtensaReferences extends GhidraScript {
    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        for (String arg : args) {
            Address target = toAddr(Long.decode(arg));
            println("TARGET " + target);
            ReferenceIterator refs = currentProgram.getReferenceManager().getReferencesTo(target);
            boolean found = false;
            while (refs.hasNext()) {
                found = true;
                Reference ref = refs.next();
                println("  " + ref.getFromAddress() + " " + ref.getReferenceType() + " " + ref.getOperandIndex());
            }
            if (!found) println("  (no references)");
        }
    }
}
