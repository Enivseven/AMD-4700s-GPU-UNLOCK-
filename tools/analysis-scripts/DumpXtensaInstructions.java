// Disassemble a bounded range in memory only, useful for computed jump targets.
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Listing;
import java.io.FileWriter;
import java.io.PrintWriter;

public class DumpXtensaInstructions extends GhidraScript {
    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length != 3) throw new IllegalArgumentException("usage: DumpXtensaInstructions.java START MAX_INSTRUCTIONS OUTPUT_TSV");
        Address start = toAddr(Long.decode(args[0]));
        int max = Integer.decode(args[1]);
        DisassembleCommand command = new DisassembleCommand(start, null, true);
        if (!command.applyTo(currentProgram, monitor)) throw new IllegalStateException(command.getStatusMsg());
        Listing listing = currentProgram.getListing();
        try (PrintWriter out = new PrintWriter(new FileWriter(args[2]))) {
            out.println("address\tlength\tbytes\tinstruction\tflows");
            Address cursor = start;
            for (int i = 0; i < max; i++) {
                Instruction instruction = listing.getInstructionAt(cursor);
                if (instruction == null) break;
                StringBuilder bytes = new StringBuilder();
                for (byte b : instruction.getBytes()) bytes.append(String.format("%02x", b & 0xff));
                StringBuilder flows = new StringBuilder();
                for (Address flow : instruction.getFlows()) {
                    if (flows.length() != 0) flows.append(',');
                    flows.append(flow);
                }
                out.printf("%s\t%d\t%s\t%s\t%s%n", cursor, instruction.getLength(), bytes, instruction, flows);
                cursor = cursor.add(instruction.getLength());
            }
        }
    }
}
