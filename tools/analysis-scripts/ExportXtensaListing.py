# Ghidra headless post-script: export instructions and functions to TSV.
args = getScriptArgs()
if len(args) != 1:
    raise RuntimeError('usage: ExportXtensaListing.py OUTPUT_PREFIX')
prefix = args[0]
listing = currentProgram.getListing()

instructions_path = prefix + '.instructions.tsv'
out = open(instructions_path, 'w')
out.write('address\tlength\tmnemonic_and_operands\n')
for instruction in listing.getInstructions(True):
    out.write('%s\t%d\t%s\n' % (
        instruction.getAddress(), instruction.getLength(), instruction))
out.close()

functions_path = prefix + '.functions.tsv'
out = open(functions_path, 'w')
out.write('entry\tname\tbody_bytes\n')
functions = currentProgram.getFunctionManager().getFunctions(True)
for function in functions:
    out.write('%s\t%s\t%d\n' % (
        function.getEntryPoint(), function.getName(),
        function.getBody().getNumAddresses()))
out.close()
print('Exported ' + instructions_path + ' and ' + functions_path)
