// Print static references to addresses supplied as script arguments.
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.symbol.Reference;

public class PrintReferences extends GhidraScript {
    @Override
    public void run() throws Exception {
        for (String arg : getScriptArgs()) {
            Address target = toAddr(Long.decode(arg));
            println("TARGET " + target);
            for (Reference ref : getReferencesTo(target)) println(ref.toString());
        }
    }
}
