# Inverted pendulum rigs to consider: published builds, parts, printed parts (survey, 2026-12-22)

For plan 10 (stage P4, the real rig). Nothing is bought or built. "Checked" = read at the source on 2026-12-22;
"from search" = only a search summary, to verify before relying on it. No prices are quoted except totals the
authors state themselves.

## 1. Three kinds of rig
| Kind | Moving parts | Size | Sensors | Fit for one pico2-ice |
|---|---|---|---|---|
| Rotary (Furuta): a motor turns a horizontal arm, the pendulum hangs on its end | 1 motor, 2 bearings, slip ring or loose cable | fits on a desk corner, clamps to a table | pendulum angle + motor angle | **best**: compact, no end stops to crash into, one PWM motor |
| Reaction wheel: the pendulum carries a motor with a flywheel | 1 brushless motor | smallest | pendulum angle + wheel speed | good mechanically; the brushless motor needs its own driver board running field-oriented control |
| Cart on a rail: a belt moves a cart, the pendulum hangs from it | stepper or DC motor, belt, rail, cart | 0.5–1 m long | pendulum angle + cart position | the classic task (matches most CTRNN pole-balancing papers); needs limit switches and more space |

## 2. Published builds
| Build | Kind | Printed parts | Bought parts (as listed by the author) | Licence | Status |
|---|---|---|---|---|---|
| **armandpl/furuta** https://github.com/armandpl/furuta | rotary | STL and STEP in `robot/hardware/` (v1, v2): arm, motor mount, pendulum joint, shaft collars, weight with captive nut, table clamp | 9.7:1 metal gearmotor 25D x 63L 12 V with 48 CPR encoder; TI DRV8871 motor driver; CUI AMT103-V encoder (pendulum) + wide base; TI level shifter (the encoders are 5 V); 2 ball bearings 8x22x7; slip ring (Adafruit); 2 rods 8 mm; 12 V 2 A supply; Seeed XIAO SAMD21; small PCB, 3 capacitors, 1 resistor; M3 screws, one M12x60 for the clamp. A Digi-Key cart link is in the README | **none stated** (ask the author before reuse) | checked; active (last push 2026-12-01); assembly notes are work in progress; also has a simulation and reinforcement-learning code |
| **SimpleFOC reaction wheel pendulum** https://github.com/askuric/Arduino-FOC-reaction-wheel-inverted-pendulum , docs https://docs.simplefoc.com/simplefoc_pendulum | reaction wheel | 3 parts (+1 optional), STL, STEP and SolidWorks: wheel (100 g, 70 % infill, fine layers), arm (20 g), base with bearings (60 g) | gimbal brushless motor (author's iPower GM4108 is discontinued; any similar gimbal motor with changed mounting holes); 2 CUI AMT103 encoders (about 20 USD each, per the author); SimpleFOCShield driver on an Arduino; screws and bearings | MIT | checked; swing-up and balancing shown in the README video |
| **Francis Bessette** https://francis-bessette.github.io/InvertedPendulum , code https://github.com/Francis-Bessette/invertedPendulum | cart | base and pendulum, friction fits, no fasteners; no STL link on the page | Arduino Uno; 12 V stepper; DRV8825 driver; encoder (type not given); belt kit with pulleys; 2 linear rails 500 mm; wood and acrylic | not stated | checked (page only); built to a stated 100 USD budget; code based on Ian Carey's https://iancarey.ie/projects/invertedpendulum |
| Howard, "A Modular 3D-Printed Inverted Pendulum" (Plymouth, 2019) https://pearl.plymouth.ac.uk/handle/10026.1/15015 | cart | motor base, pulley ends, cart; design files said to be freely available | stepper motor, GT2 belt and pulleys, incremental encoder (2,000 pulses per turn) | not seen | from search |
| Turner and Cooley, ASEE 2015 https://peer.asee.org/23404 | cart | printed cart and mounts | NEMA17 stepper, Arduino Uno, rotary encoder; under 100 USD per unit (authors) | "open source" (files said to be published) | from search |
| Instructables "Inverted Pendulum: Control Theory and Dynamics" https://instructables.com/Inverted-Pendulum-Control-Theory-and-Dynamics | cart | 24 printed parts | NEMA17 + A4988, GT2 belt and 2 pulleys, 16 skateboard bearings, PVC pipe rails, Arduino Uno | not seen | from search; the page did not load for a closer read |
| ZIPY https://hackaday.io/project/158289-zipy-zipy-inverted-pendulum-yakshave | cart | printed PLA cart; OnShape model | DC motor with toothed belt | not seen | from search |
| Open-Source Inverted Pendulum (tloinny) https://hackaday.io/project/167290-open-source-inverted-pendulum | cart | arm and sensor mount STL | AS5600 magnetic angle sensor (12 bits, I2C), ultrasonic sensor for position | not seen | from search |
| Printables "Reaction Wheel (Arduino, MPU6050)" https://www.printables.com/model/828025-reaction-wheel-arduino-mpu6050 | reaction wheel | whole frame | Nidec 24H brushless motor with built-in driver (takes PWM and direction directly), MPU6050, Arduino | not seen | from search |
| Cults3D "Rotary Pendulum RL" https://cults3d.com/:1644073 | rotary | 9 STL files incl. stepper clamp and encoder supports | stepper, encoder | not seen | from search |

## 3. What each would mean for the pico2-ice
| Need | Rotary (armandpl) | Reaction wheel (SimpleFOC) | Reaction wheel (Nidec 24H) | Cart (stepper) |
|---|---|---|---|---|
| Motor command from the RP2350 | PWM + direction into a DRV8871: two free pins | a torque command to a second microcontroller that runs the motor control (serial or analog) | PWM + direction straight into the motor | step + direction pulses from a PIO program into a DRV8825/A4988 |
| Angle sensor into the RP2350 | quadrature encoder on two pins (PIO counter); 5 V parts need the level shifter. An AS5600 (3.3 V, I2C on GPIO 2/3) is a cheaper alternative with a printed magnet holder | the same | AS5600 or the IMU | quadrature encoder or AS5600 on the cart, with a cable to the cart |
| Extra safety parts | none (the arm can turn freely; limit speed in firmware) | none | none | two limit switches, firmware travel limit |
| Supply | 12 V 2 A | 12 V | 12 V | 12 V 2 A |

## 4. Recommendation
1. **Start with the rotary design (armandpl/furuta)**: complete parts list with a distributor cart, all printed parts
   as STL/STEP, one brushed gearmotor that the RP2350 can drive through a DRV8871 with two pins, and it cannot run
   into end stops. Open point: the repository has no licence; ask the author.
2. If the classic cart-and-pole task matters for comparison with the CTRNN literature, build the stepper cart
   (Howard's or Bessette's design) second: more parts, more space, limit switches.
3. The Nidec 24H reaction wheel is the cheapest and smallest way to get something balancing if a second rig is
   wanted; avoid the field-oriented-control version unless a SimpleFOC board is at hand.
Whatever the rig, plan 10's stages P0–P3 (simulation, core inputs, pendulum simulated on the PC and on the RP2350)
do not depend on it, except for choosing the equations of motion: rotary and cart pendulums differ.

## 5. To check before ordering
- armandpl's Digi-Key cart for current availability; the motor and its encoder voltage; the slip ring.
- Which angle sensor: AMT103 (quadrature, 5 V) or AS5600 (I2C, 3.3 V, needs a diametric magnet on the shaft).
- Printer bed size against the largest part of the chosen design.
- A board outside the hub for the rig, with the J2/J3 header pins it needs (`docs/reference/pin-map.md`).
