# LinkedIn post — ColdChain AI (prepared, not posted)

A fridge fails at 2 AM. By morning, 1,500 polio vaccine doses may be ruined —
and a simple "temperature too high" alarm would never have told anyone which
box to rescue first, or whether the sensor itself was lying.

So I built ColdChain AI, a vaccine and medicine cold-chain guardian.

Instead of one threshold, it separates four failure modes that look identical
to a naive alarm: a real excursion from compressor failure, slow temperature
drift creeping toward the edge, a door left open (humidity jumps, then it
recovers), and a faulty sensor stuck on one value or spiking impossibly.

Then it answers the questions that actually save doses. A Newtonian thermal
model estimates how many safe minutes each box has left — and honestly
abstains when the sensor is faulty instead of inventing a number. A
spoilage-risk score integrates degree-minutes outside the 2–8 °C band with an
uncertainty range. Alerts are ranked by doses at risk, and each rescue is
routed to the nearest fridge that is both cold enough and has room.

On my seeded synthetic demo (8 boxes, 5,070 doses): 6 alerts correctly
separated, 4,530 doses flagged at risk, the 1,500-dose excursion ranked first
and routed 4.82 km to a safe fridge, and both sensor faults quarantined with
an abstention instead of a fake verdict. 40 automated tests pass, and the core
is pure Python standard library — fully offline, which matters for clinics
with weak connectivity.

This is the kind of AI engineering I love: not a chatbot wrapper, but
signal processing, physics modelling, uncertainty handling and decision
support pointed at a real public-health problem in Pakistan and beyond.

Code, demo video and measured results: https://github.com/AhmadFarazKha/coldchain-ai

I'm Ahmad Faraz Khan, a Senior Full-Stack AI Engineer working across agentic
AI, computer vision and IoT anomaly detection. I'm open to roles in
Islamabad, Rawalpindi and across Pakistan, and to remote roles worldwide.

#ColdChain #VaccineColdChain #PublicHealth #IoT #AnomalyDetection #Python #MachineLearning #ArtificialIntelligence #HealthTech #SensorData #EdgeAI #DataScience #SoftwareEngineering #FullStackDeveloper #AIEngineer #Islamabad #Pakistan #RemoteWork #OpenToWork #TechForGood
