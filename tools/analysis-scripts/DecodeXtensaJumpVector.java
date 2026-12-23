// Decode entries in the Xtensa dispatch vector from an existing Ghidra program.
// For the SMU transfer dispatcher audited here, `addx2 a8,a3,a3` computes
// 3*index, so callers must pass stride 3 (the instruction entries are 3-byte
// Xtensa jumps). Do not infer the stride from Xtensa ADDX2's mnemonic alone.
// Run headless in read-only mode; the script requests disassembly only in memory.
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Listing;
import java.io.FileWriter;
import java.io.PrintWriter;

public class DecodeXtensaJumpVector extends GhidraScript {
    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length != 5) {
            throw new IllegalArgumentException("usage: DecodeXtensaJumpVector.java VECTOR_BASE STRIDE FIRST LAST OUTPUT_TSV");
        }
        long base = Long.decode(args[0]);
        int stride = Integer.decode(args[1]);
        int first = Integer.decode(args[2]);
        int last = Integer.decode(args[3]);
        Listing listing = currentProgram.getListing();
        Address firstAddress = toAddr(base + (long) stride * first);
        Address lastAddress = toAddr(base + (long) stride * last + stride - 1);
        listing.clearCodeUnits(firstAddress, lastAddress, false);
        try (PrintWriter out = new PrintWriter(new FileWriter(args[4]))) {
            out.println("index\taddress\tdisassemble_ok\tlength\tbytes\tinstruction\tflows");
            for (int i = first; i <= last; i++) {
                Address address = toAddr(base + (long) stride * i);
                DisassembleCommand command = new DisassembleCommand(address, null, true);
                boolean ok = command.applyTo(currentProgram, monitor);
                Instruction instruction = listing.getInstructionAt(address);
                if (instruction == null) {
                    out.printf("0x%x\t%s\t%s\t\t\t\t%s%n", i, address, ok, command.getStatusMsg());
                    continue;
                }
                StringBuilder bytes = new StringBuilder();
                for (byte b : instruction.getBytes()) bytes.append(String.format("%02x", b & 0xff));
                StringBuilder flows = new StringBuilder();
                for (Address flow : instruction.getFlows()) {
                    if (flows.length() != 0) flows.append(',');
                    flows.append(flow);
                }
                out.printf("0x%x\t%s\t%s\t%d\t%s\t%s\t%s%n", i, address, ok,
                        instruction.getLength(), bytes, instruction, flows);
            }
        }
        println("Decoded vector range to " + args[3]);
    }
}
