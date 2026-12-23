# 4700S specimen acquisition checklist

Use this before paying for a 4700S kit. The integrated GPU is an unverified research possibility and must be valued at **zero** in the purchase decision. This checklist checks platform value and whether the specimen can answer the research questions; it does not try to activate the GPU.

## Before meeting the seller

- Confirm the offer is for the 4700S motherboard, CPU, cooler and onboard GDDR6; list separately anything missing or included (PSU, case, discrete graphics card).
- Ask whether the board is the 8 GB or 16 GB version. Treat “16 GB” as unconfirmed until the seller can show firmware/OS capacity or a legible board/component identifier.
- Ask for a cold-start video showing the board POSTing with a discrete graphics card. The 4700S kit has no motherboard display output; a working display requires the add-in card.
- Ask which BIOS version is installed and whether the board has ever been modified or repaired. Do not request a BIOS update or unlock attempt.
- Agree that the seller can demonstrate it operating at stock settings with a discrete GPU and ordinary memory test/OS use.

## At inspection

- Photograph the board front and rear, board part/revision, labels, cooler, memory/package markings and flash-chip marking if accessible without removing the cooler.
- Cold boot at stock settings. Check POST, BIOS setup, CPU identification, reported GDDR6 capacity, temperatures and stability.
- If a discrete GPU and Linux live system are available, save the full PCI tree and driver logs. A seller who cannot provide Linux evidence can still sell a usable platform, but it will leave the GPU question unanswered.
- Check the PCIe slot with the included/known-good card, storage/SATA, network, USB and audio ports that matter to your use.
- Ask whether returns are possible if it fails the demonstrated stock configuration. Do not treat a successful CPU boot as evidence of integrated-GPU operation.

## Price decision

- At **400 RON**, it is a reasonable experimental CPU/board purchase if it passes the stock checks and you have a use for the platform with a discrete GPU. Sixteen GB makes it more useful for local workloads; the GDDR6 is soldered and cannot be moved to another PC.
- At **500 RON**, buy only if its CPU/platform value works for you without GPU recovery.
- Do not pay extra for a GPU-unlock claim without a reproducible 4700S PCI enumeration and compute result. BC-250 CU-unlock success does not establish this.
- If the kit cannot be demonstrated working, price it as a repair gamble and decline if that loss is unacceptable.

## Preserve the specimen for research

After acquisition, keep it at stock settings. Record board and memory identity, make a read-only PCI/OS capture, and obtain two matching full SPI reads before firmware interpretation. Do not flash, alter setup, write registers or change voltage during this research phase. Follow [`EXPERIMENT_PLAN.md`](EXPERIMENT_PLAN.md) for the complete capture and recovery sequence.
