# RPU-1 · аппаратные референсы

Совпадения по тексту CAD и CSV требуют сверки с BOM и схемой. Уточните корпус, ревизию и лицензию перед переносом.

## Упоминания компонентов

- **XC7Z020** — dongle, eagle, som, zynq-ddr
- **XC7Z010** — sdr5, som, zynq-ddr, zynq-sdr
- **AD9364** — murphy, zynq-sdr
- **AD9363** — eagle, sdr5, zynq-sdr
- **FT601Q-B** — murphy
- **FT601** — murphy
- **FT2232HL** — zynq-ddr
- **FT2232H** — eagle, zynq-ddr
- **USB5744** — hub-alt, usb-hub
- **USB3320** — eagle, ulpi, zynq-ddr, zynq-sdr
- **DP83867IR** — нет текстовых совпадений
- **DP83867** — ethernet
- **MT41K256M16TW** — eagle, som, zynq-ddr
- **W25Q256JV** — flash, som
- **W25Q128** — flash, som, zynq-ddr, zynq-sdr
- **HD3SS3212** — ss-mux, usb-hub
- **TUSB320LAI** — cc
- **TUSB320** — cc

## [xmyoot/custom-round-pcb-led-flash](https://github.com/xmyoot/custom-round-pcb-led-flash/tree/5e0327bf5547ef555b6222ea534aa3d0d8a67355)

TUSB320LAI mentioned in design description. CC only.

Лицензии и уведомления — проверить вручную

Файлы CAD

- [Round_LED_Flash.kicad_pcb](<cc/Round_LED_Flash.kicad_pcb>) TUSB320, TUSB320LAI
- [Round_LED_Flash.kicad_sch](<cc/Round_LED_Flash.kicad_sch>) TUSB320, TUSB320LAI

## [john-luan/SDR-dongle](https://github.com/john-luan/SDR-dongle/tree/1861a1b339c4064f057cf5e1f721f089c28d0b08)

Zynq + AD936x. Read README about layout problems.

Лицензии и уведомления — LICENSE

Файлы CAD

- [hardware/BTB_Connector.kicad_sch](<dongle/hardware/BTB_Connector.kicad_sch>) 
- [hardware/PL_Config.kicad_sch](<dongle/hardware/PL_Config.kicad_sch>) XC7Z020
- [hardware/PL_Connector.kicad_sch](<dongle/hardware/PL_Connector.kicad_sch>) XC7Z020
- [hardware/PL_Transceiver.kicad_sch](<dongle/hardware/PL_Transceiver.kicad_sch>) XC7Z020
- [hardware/PS_Config.kicad_sch](<dongle/hardware/PS_Config.kicad_sch>) XC7Z020
- [hardware/PS_DDR.kicad_sch](<dongle/hardware/PS_DDR.kicad_sch>) XC7Z020
- [hardware/Power_Manage.kicad_sch](<dongle/hardware/Power_Manage.kicad_sch>) 
- [hardware/Transceiver_Power.kicad_sch](<dongle/hardware/Transceiver_Power.kicad_sch>) 
- [hardware/Transceiver_RF.kicad_sch](<dongle/hardware/Transceiver_RF.kicad_sch>) 
- [hardware/USB_Connector.kicad_sch](<dongle/hardware/USB_Connector.kicad_sch>) 
- [hardware/ZYNQ_PL.kicad_sch](<dongle/hardware/ZYNQ_PL.kicad_sch>) 
- [hardware/ZYNQ_PS.kicad_sch](<dongle/hardware/ZYNQ_PS.kicad_sch>) 
- [hardware/zynq_sdr_dongle.kicad_pcb](<dongle/hardware/zynq_sdr_dongle.kicad_pcb>) XC7Z020
- [hardware/zynq_sdr_dongle.kicad_sch](<dongle/hardware/zynq_sdr_dongle.kicad_sch>) XC7Z020

## [zkf0100007/EagleSDR-Pi](https://github.com/zkf0100007/EagleSDR-Pi/tree/25b4de99f3fb3c6bf4ce1dd854342d54a6a23031)

Zynq SDR. Verify actual schematic and CAD availability.

Лицензии и уведомления — LICENSE

Файлы CAD

- [hardware/EagleSDR_Pi0506_MPS.pcb](<eagle/hardware/EagleSDR_Pi0506_MPS.pcb>) AD9363, FT2232H, MT41K256M16TW, USB3320, XC7Z020
- [hardware/EagleSDR_Pi0506_MPS.sch](<eagle/hardware/EagleSDR_Pi0506_MPS.sch>) AD9363, FT2232H, MT41K256M16TW, USB3320, XC7Z020

## [azonenberg/latentpacket](https://github.com/azonenberg/latentpacket/tree/5f98b28c0d688d8fac8ca0c6391eb2944b9bc4a9)

DP83867 family, QFN48. Do not copy PAP64 pin numbers.

Лицензии и уведомления — LICENSE

Файлы CAD

- [latentpink/pcb/fpga.kicad_sch](<ethernet/latentpink/pcb/fpga.kicad_sch>) 
- [latentpink/pcb/latentpink.kicad_pcb](<ethernet/latentpink/pcb/latentpink.kicad_pcb>) DP83867
- [latentpink/pcb/latentpink.kicad_sch](<ethernet/latentpink/pcb/latentpink.kicad_sch>) DP83867
- [latentpink/pcb/mgmt.kicad_sch](<ethernet/latentpink/pcb/mgmt.kicad_sch>) 
- [latentpink/pcb/phy.kicad_sch](<ethernet/latentpink/pcb/phy.kicad_sch>) 
- [latentpink/pcb/psu.kicad_sch](<ethernet/latentpink/pcb/psu.kicad_sch>) 
- [latentpink/pcb/qdr.kicad_sch](<ethernet/latentpink/pcb/qdr.kicad_sch>) 
- [latentpink/pcb/qsgmii-power.kicad_sch](<ethernet/latentpink/pcb/qsgmii-power.kicad_sch>) 
- [latentpink/pcb/rgmii.kicad_sch](<ethernet/latentpink/pcb/rgmii.kicad_sch>) 
- [latentpink/pcb/sgmii.kicad_sch](<ethernet/latentpink/pcb/sgmii.kicad_sch>) DP83867

## [PTR-projects/PTR_mega_hardware](https://github.com/PTR-projects/PTR_mega_hardware/tree/d7619f9104854c3aeee5abc4d49a7307cdd9f443)

W25Q256JV. Check ordering code and boot mode.

Лицензии и уведомления — LICENSE

Файлы CAD

- [PTR_mega_pcb/IO.kicad_sch](<flash/PTR_mega_pcb/IO.kicad_sch>) 
- [PTR_mega_pcb/PSU.kicad_sch](<flash/PTR_mega_pcb/PSU.kicad_sch>) 
- [PTR_mega_pcb/PTR_mega_pcb.kicad_pcb](<flash/PTR_mega_pcb/PTR_mega_pcb.kicad_pcb>) W25Q128, W25Q256JV
- [PTR_mega_pcb/PTR_mega_pcb.kicad_sch](<flash/PTR_mega_pcb/PTR_mega_pcb.kicad_sch>) 
- [PTR_mega_pcb/igniters.kicad_sch](<flash/PTR_mega_pcb/igniters.kicad_sch>) 
- [PTR_mega_pcb/interfaces.kicad_sch](<flash/PTR_mega_pcb/interfaces.kicad_sch>) W25Q128
- [PTR_mega_pcb/sensors.kicad_sch](<flash/PTR_mega_pcb/sensors.kicad_sch>) 

## [antmicro/ftdi-toolkit](https://github.com/antmicro/ftdi-toolkit/tree/6e39ebff19d7230bfa5b8266008d1ca5334f2021)

FT2232H/FT4232H, level shifting. Verify Vivado separately.

Лицензии и уведомления — LICENSE

Файлы CAD

- [debug-toolkit.kicad_pcb](<ftdi/debug-toolkit.kicad_pcb>) 
- [debug-toolkit.kicad_sch](<ftdi/debug-toolkit.kicad_sch>) 

## [bluesatunsw/owr](https://github.com/bluesatunsw/owr/tree/05f0dfee14ac63acef1aca60da9607ad5be8431b)

USB5744/2G alternative board.

Лицензии и уведомления — LICENSE, src/can_converter_firmware/LICENSE.md

Файлы CAD

- [src/VH4_extender_elec/VH4_extender.kicad_pcb](<hub-alt/src/VH4_extender_elec/VH4_extender.kicad_pcb>) 
- [src/VH4_extender_elec/VH4_extender.kicad_sch](<hub-alt/src/VH4_extender_elec/VH4_extender.kicad_sch>) 
- [src/besc_elec/gatedriver.kicad_sch](<hub-alt/src/besc_elec/gatedriver.kicad_sch>) 
- [src/besc_elec/mosfets.kicad_sch](<hub-alt/src/besc_elec/mosfets.kicad_sch>) 
- [src/besc_elec/vesc2.kicad_pcb](<hub-alt/src/besc_elec/vesc2.kicad_pcb>) 
- [src/besc_elec/vesc2.kicad_sch](<hub-alt/src/besc_elec/vesc2.kicad_sch>) 
- [src/can_converter_elec/MCU.kicad_sch](<hub-alt/src/can_converter_elec/MCU.kicad_sch>) 
- [src/can_converter_elec/PSU.kicad_sch](<hub-alt/src/can_converter_elec/PSU.kicad_sch>) 
- [src/can_converter_elec/can_converter.kicad_pcb](<hub-alt/src/can_converter_elec/can_converter.kicad_pcb>) 
- [src/can_converter_elec/can_converter.kicad_sch](<hub-alt/src/can_converter_elec/can_converter.kicad_sch>) 
- [src/can_converter_elec/transceiver.kicad_sch](<hub-alt/src/can_converter_elec/transceiver.kicad_sch>) 
- [src/can_terminator_elec/can_terminator.kicad_pcb](<hub-alt/src/can_terminator_elec/can_terminator.kicad_pcb>) 
- [src/can_terminator_elec/can_terminator.kicad_sch](<hub-alt/src/can_terminator_elec/can_terminator.kicad_sch>) 
- [src/computing_power_hub_elec/computing-power-hub.kicad_pcb](<hub-alt/src/computing_power_hub_elec/computing-power-hub.kicad_pcb>) 
- [src/computing_power_hub_elec/computing-power-hub.kicad_sch](<hub-alt/src/computing_power_hub_elec/computing-power-hub.kicad_sch>) 
- [src/computing_power_hub_elec/connectors.kicad_sch](<hub-alt/src/computing_power_hub_elec/connectors.kicad_sch>) 
- [src/computing_power_hub_elec/regulators.kicad_sch](<hub-alt/src/computing_power_hub_elec/regulators.kicad_sch>) 
- [src/debug_adapter_elec/debug_adapter.kicad_pcb](<hub-alt/src/debug_adapter_elec/debug_adapter.kicad_pcb>) 
- [src/debug_adapter_elec/debug_adapter.kicad_sch](<hub-alt/src/debug_adapter_elec/debug_adapter.kicad_sch>) 
- [src/encoder_connector_board_elec/connector_board.kicad_pcb](<hub-alt/src/encoder_connector_board_elec/connector_board.kicad_pcb>) 
- [src/encoder_connector_board_elec/connector_board.kicad_sch](<hub-alt/src/encoder_connector_board_elec/connector_board.kicad_sch>) 
- [src/encoder_elec/bluesat_encoder_board.kicad_pcb](<hub-alt/src/encoder_elec/bluesat_encoder_board.kicad_pcb>) 
- [src/encoder_elec/bluesat_encoder_board.kicad_sch](<hub-alt/src/encoder_elec/bluesat_encoder_board.kicad_sch>) 
- [src/kinect_adaptor_elec/kinect_adaptor.kicad_pcb](<hub-alt/src/kinect_adaptor_elec/kinect_adaptor.kicad_pcb>) 
- [src/kinect_adaptor_elec/kinect_adaptor.kicad_sch](<hub-alt/src/kinect_adaptor_elec/kinect_adaptor.kicad_sch>) 
- [src/led_beacon_elec/led_beacon.kicad_pcb](<hub-alt/src/led_beacon_elec/led_beacon.kicad_pcb>) 
- [src/led_beacon_elec/led_beacon.kicad_sch](<hub-alt/src/led_beacon_elec/led_beacon.kicad_sch>) 
- [src/main_power_hub_elec/main_power_hub/gate_driver.kicad_sch](<hub-alt/src/main_power_hub_elec/main_power_hub/gate_driver.kicad_sch>) 
- [src/main_power_hub_elec/main_power_hub/main_power_hub.kicad_pcb](<hub-alt/src/main_power_hub_elec/main_power_hub/main_power_hub.kicad_pcb>) 
- [src/main_power_hub_elec/main_power_hub/main_power_hub.kicad_sch](<hub-alt/src/main_power_hub_elec/main_power_hub/main_power_hub.kicad_sch>) 
- [src/main_power_hub_elec/main_power_hub/mosfets.kicad_sch](<hub-alt/src/main_power_hub_elec/main_power_hub/mosfets.kicad_sch>) 
- [src/main_power_hub_elec/main_power_hub/power.kicad_sch](<hub-alt/src/main_power_hub_elec/main_power_hub/power.kicad_sch>) 
- [src/main_power_hub_elec/mpm_test_board/mpm_test_board.kicad_pcb](<hub-alt/src/main_power_hub_elec/mpm_test_board/mpm_test_board.kicad_pcb>) 
- [src/main_power_hub_elec/mpm_test_board/mpm_test_board.kicad_sch](<hub-alt/src/main_power_hub_elec/mpm_test_board/mpm_test_board.kicad_sch>) 
- [src/neo_adaptor_elec/neo_adaptor_elec.kicad_pcb](<hub-alt/src/neo_adaptor_elec/neo_adaptor_elec.kicad_pcb>) 
- [src/neo_adaptor_elec/neo_adaptor_elec.kicad_sch](<hub-alt/src/neo_adaptor_elec/neo_adaptor_elec.kicad_sch>) 
- [src/stepper_driver_elec/channel.kicad_sch](<hub-alt/src/stepper_driver_elec/channel.kicad_sch>) 
- [src/stepper_driver_elec/power.kicad_sch](<hub-alt/src/stepper_driver_elec/power.kicad_sch>) 
- [src/stepper_driver_elec/stepper-driver.kicad_pcb](<hub-alt/src/stepper_driver_elec/stepper-driver.kicad_pcb>) 
- [src/stepper_driver_elec/stepper-driver.kicad_sch](<hub-alt/src/stepper_driver_elec/stepper-driver.kicad_sch>) 
- [src/system_power_hub_elec/system_power_hub/gate_driver.kicad_sch](<hub-alt/src/system_power_hub_elec/system_power_hub/gate_driver.kicad_sch>) 
- [src/system_power_hub_elec/system_power_hub/mosfets.kicad_sch](<hub-alt/src/system_power_hub_elec/system_power_hub/mosfets.kicad_sch>) 
- [src/system_power_hub_elec/system_power_hub/power.kicad_sch](<hub-alt/src/system_power_hub_elec/system_power_hub/power.kicad_sch>) 
- [src/system_power_hub_elec/system_power_hub/system_power_hub.kicad_pcb](<hub-alt/src/system_power_hub_elec/system_power_hub/system_power_hub.kicad_pcb>) 
- [src/system_power_hub_elec/system_power_hub/system_power_hub.kicad_sch](<hub-alt/src/system_power_hub_elec/system_power_hub/system_power_hub.kicad_sch>) 
- [src/usb_power_board_elec/STM_memory.kicad_sch](<hub-alt/src/usb_power_board_elec/STM_memory.kicad_sch>) 
- [src/usb_power_board_elec/connectors.kicad_sch](<hub-alt/src/usb_power_board_elec/connectors.kicad_sch>) 
- [src/usb_power_board_elec/powerboard.kicad_sch](<hub-alt/src/usb_power_board_elec/powerboard.kicad_sch>) 
- [src/usb_power_board_elec/usb-hub1.kicad_sch](<hub-alt/src/usb_power_board_elec/usb-hub1.kicad_sch>) USB5744
- [src/usb_power_board_elec/usb_power_board.kicad_pcb](<hub-alt/src/usb_power_board_elec/usb_power_board.kicad_pcb>) USB5744
- [src/usb_power_board_elec/usb_power_board.kicad_sch](<hub-alt/src/usb_power_board_elec/usb_power_board.kicad_sch>) 
- [src/vesc_elec/CAN.kicad_sch](<hub-alt/src/vesc_elec/CAN.kicad_sch>) 
- [src/vesc_elec/IMU.kicad_sch](<hub-alt/src/vesc_elec/IMU.kicad_sch>) 
- [src/vesc_elec/Power.kicad_sch](<hub-alt/src/vesc_elec/Power.kicad_sch>) 
- [src/vesc_elec/STM32F4 64LQFP.kicad_sch](<hub-alt/src/vesc_elec/STM32F4 64LQFP.kicad_sch>) 
- [src/vesc_elec/hall_filters.kicad_sch](<hub-alt/src/vesc_elec/hall_filters.kicad_sch>) 
- [src/vesc_elec/mosfets.kicad_sch](<hub-alt/src/vesc_elec/mosfets.kicad_sch>) 
- [src/vesc_elec/temp.kicad_sch](<hub-alt/src/vesc_elec/temp.kicad_sch>) 
- [src/vesc_elec/vesc.kicad_pcb](<hub-alt/src/vesc_elec/vesc.kicad_pcb>) 
- [src/vesc_elec/vesc.kicad_sch](<hub-alt/src/vesc_elec/vesc.kicad_sch>) 

## [MillePoels/MurPhySDR](https://github.com/MillePoels/MurPhySDR/tree/2fa50557893fb84acc6cedd09ca8fbd2f4cf20d8)

AD9364 + FT601Q-B-T, Artix-7, hardware/kicad.

Лицензии и уведомления — LICENSE

Файлы CAD

- [hardware/kicad/AD9364_IO.kicad_sch](<murphy/hardware/kicad/AD9364_IO.kicad_sch>) AD9364
- [hardware/kicad/AD9364_RF.kicad_sch](<murphy/hardware/kicad/AD9364_RF.kicad_sch>) AD9364
- [hardware/kicad/AD9364_power-supply.kicad_sch](<murphy/hardware/kicad/AD9364_power-supply.kicad_sch>) AD9364
- [hardware/kicad/AD9464.kicad_sch](<murphy/hardware/kicad/AD9464.kicad_sch>) AD9364
- [hardware/kicad/FT601Q.kicad_sch](<murphy/hardware/kicad/FT601Q.kicad_sch>) FT601, FT601Q-B
- [hardware/kicad/MurPhySDR.kicad_pcb](<murphy/hardware/kicad/MurPhySDR.kicad_pcb>) AD9364, FT601, FT601Q-B
- [hardware/kicad/MurPhySDR.kicad_sch](<murphy/hardware/kicad/MurPhySDR.kicad_sch>) AD9364, FT601
- [hardware/kicad/Xilinx_Artix-7.kicad_sch](<murphy/hardware/kicad/Xilinx_Artix-7.kicad_sch>) 
- [hardware/kicad/Xilinx_Artix-7_Banks.kicad_sch](<murphy/hardware/kicad/Xilinx_Artix-7_Banks.kicad_sch>) 
- [hardware/kicad/Xilinx_Artix-7_power-supply.kicad_sch](<murphy/hardware/kicad/Xilinx_Artix-7_power-supply.kicad_sch>) 
- [hardware/kicad/power-supply.kicad_sch](<murphy/hardware/kicad/power-supply.kicad_sch>) 

## [gabriel-tenma-white/sdr5](https://github.com/gabriel-tenma-white/sdr5/tree/4bec88b592ba4228dc105dae5ea1dbfd0d4ee9f6)

Zynq + DDR3 x32 + AD9363, gEDA. Symbols: https://github.com/gabriel-tenma-white/sym

Лицензии и уведомления — проверить вручную

Файлы CAD

- [adc_module.pcb](<sdr5/adc_module.pcb>) 
- [adc_module.sch](<sdr5/adc_module.sch>) 
- [sd_breakout.pcb](<sdr5/sd_breakout.pcb>) 
- [sd_breakout.sch](<sdr5/sd_breakout.sch>) 
- [sdr5_2.pcb](<sdr5/sdr5_2.pcb>) 
- [sdr5_2.sch](<sdr5/sdr5_2.sch>) AD9363, XC7Z010
- [zynq_som_2.pcb](<sdr5/zynq_som_2.pcb>) 
- [zynq_som_2.sch](<sdr5/zynq_som_2.sch>) XC7Z010

## [pinguz97/Zynq-SoM](https://github.com/pinguz97/Zynq-SoM/tree/ad96951a225fbf9f263b555ef070a536b09ff710)

Zynq 7020 + DDR3L, KiCad.

Лицензии и уведомления — LICENSE

Файлы CAD

- [Zynq_SoM.kicad_pcb](<som/Zynq_SoM.kicad_pcb>) MT41K256M16TW, W25Q128, W25Q256JV, XC7Z020
- [Zynq_SoM.kicad_sch](<som/Zynq_SoM.kicad_sch>) 
- [schematic/DDR3L.kicad_sch](<som/schematic/DDR3L.kicad_sch>) MT41K256M16TW, XC7Z020
- [schematic/Ethernet PHY.kicad_sch](<som/schematic/Ethernet PHY.kicad_sch>) 
- [schematic/Power.kicad_sch](<som/schematic/Power.kicad_sch>) 
- [schematic/Sensors.kicad_sch](<som/schematic/Sensors.kicad_sch>) 
- [schematic/connectors.kicad_sch](<som/schematic/connectors.kicad_sch>) 
- [schematic/emmc.kicad_sch](<som/schematic/emmc.kicad_sch>) W25Q128
- [schematic/power_architecture.kicad_sch](<som/schematic/power_architecture.kicad_sch>) XC7Z020, XC7Z010
- [schematic/revision_changes.kicad_sch](<som/schematic/revision_changes.kicad_sch>) 
- [schematic/system_controller.kicad_sch](<som/schematic/system_controller.kicad_sch>) 
- [schematic/usb_hs_phy.kicad_sch](<som/schematic/usb_hs_phy.kicad_sch>) 
- [schematic/zynq_PL_b13.kicad_sch](<som/schematic/zynq_PL_b13.kicad_sch>) XC7Z020
- [schematic/zynq_PS_b500_b501.kicad_sch](<som/schematic/zynq_PS_b500_b501.kicad_sch>) XC7Z020
- [schematic/zynq_b33_b34_b35.kicad_sch](<som/schematic/zynq_b33_b34_b35.kicad_sch>) XC7Z020
- [schematic/zynq_config.kicad_sch](<som/schematic/zynq_config.kicad_sch>) XC7Z020
- [schematic/zynq_ddr.kicad_sch](<som/schematic/zynq_ddr.kicad_sch>) 
- [schematic/zynq_power.kicad_sch](<som/schematic/zynq_power.kicad_sch>) XC7Z020
- [scripts/carrier_template/carrier_template.kicad_pcb](<som/scripts/carrier_template/carrier_template.kicad_pcb>) 

## [TheHexaCube/hexahub](https://github.com/TheHexaCube/hexahub/tree/77cf3cd47ace2b7af28b4da0faf8b6bfec376a3a)

HD3SS3212IRKSR SuperSpeed mux.

Лицензии и уведомления — проверить вручную

Файлы CAD

- [hexahub.kicad_pcb](<ss-mux/hexahub.kicad_pcb>) HD3SS3212
- [hexahub.kicad_sch](<ss-mux/hexahub.kicad_sch>) 
- [pd_port.kicad_sch](<ss-mux/pd_port.kicad_sch>) HD3SS3212
- [usb2_type_a_port.kicad_sch](<ss-mux/usb2_type_a_port.kicad_sch>) 
- [usb3_type_a_port.kicad_sch](<ss-mux/usb3_type_a_port.kicad_sch>) 

## [twam/PmodUsbUlpi](https://github.com/twam/PmodUsbUlpi/tree/4f5a5a25cad06c008a1b27661c4e01e9d88eeea0)

USB3320 PHY on separate module.

Лицензии и уведомления — проверить вручную

Файлы CAD

- [PmodUsbUlpi.kicad_pcb](<ulpi/PmodUsbUlpi.kicad_pcb>) USB3320
- [PmodUsbUlpi.sch](<ulpi/PmodUsbUlpi.sch>) USB3320

## [shyver/Industrial-USB3-Hub-USB5744](https://github.com/shyver/Industrial-USB3-Hub-USB5744/tree/ba8dd5b38f3bf1132bb7ef9c43f653159ff8b5e9)

USB5744 hub. Check upstream connector and power topology.

Лицензии и уведомления — LICENSE

Файлы CAD

- [kicad/industrial_usb_hub/downstream.kicad_sch](<usb-hub/kicad/industrial_usb_hub/downstream.kicad_sch>) 
- [kicad/industrial_usb_hub/hub_controller.kicad_sch](<usb-hub/kicad/industrial_usb_hub/hub_controller.kicad_sch>) USB5744
- [kicad/industrial_usb_hub/industrial_usb_hub.kicad_pcb](<usb-hub/kicad/industrial_usb_hub/industrial_usb_hub.kicad_pcb>) HD3SS3212, USB5744
- [kicad/industrial_usb_hub/industrial_usb_hub.kicad_sch](<usb-hub/kicad/industrial_usb_hub/industrial_usb_hub.kicad_sch>) 
- [kicad/industrial_usb_hub/power.kicad_sch](<usb-hub/kicad/industrial_usb_hub/power.kicad_sch>) 
- [kicad/industrial_usb_hub/upstream.kicad_sch](<usb-hub/kicad/industrial_usb_hub/upstream.kicad_sch>) HD3SS3212

## [findasifrahman/zynq_soc_board_v1](https://github.com/findasifrahman/zynq_soc_board_v1/tree/9cf21b3008acbd0ce039d6725ba8b3a617e0212c)

XC7Z020-2CLG400I, 2 x MT41K256M16TW-107 IT:P, USB3320C. W25Q128, RTL8211F.

Лицензии и уведомления — library/LICENSE

Файлы CAD

- [Mezzanine Connectors.kicad_sch](<zynq-ddr/Mezzanine Connectors.kicad_sch>) 
- [USB-2-HS.kicad_sch](<zynq-ddr/USB-2-HS.kicad_sch>) USB3320
- [ethernet.kicad_sch](<zynq-ddr/ethernet.kicad_sch>) 
- [hdmi.kicad_sch](<zynq-ddr/hdmi.kicad_sch>) 
- [power.kicad_sch](<zynq-ddr/power.kicad_sch>) 
- [zynq_ddr.kicad_sch](<zynq-ddr/zynq_ddr.kicad_sch>) MT41K256M16TW, XC7Z020, XC7Z010
- [zynq_jtag.kicad_sch](<zynq-ddr/zynq_jtag.kicad_sch>) FT2232H, FT2232HL, XC7Z020, XC7Z010
- [zynq_power.kicad_sch](<zynq-ddr/zynq_power.kicad_sch>) XC7Z020, XC7Z010
- [zynq_processing_system_ps.kicad_sch](<zynq-ddr/zynq_processing_system_ps.kicad_sch>) W25Q128, XC7Z020, XC7Z010
- [zynq_programmable_logic.kicad_sch](<zynq-ddr/zynq_programmable_logic.kicad_sch>) XC7Z020, XC7Z010
- [zynq_soc_board_v1.kicad_pcb](<zynq-ddr/zynq_soc_board_v1.kicad_pcb>) USB3320, FT2232H, FT2232HL, MT41K256M16TW, W25Q128, XC7Z020, XC7Z010
- [zynq_soc_board_v1.kicad_sch](<zynq-ddr/zynq_soc_board_v1.kicad_sch>) 

## [kangyuzhe666/ZYNQ7010-7020_AD9363](https://github.com/kangyuzhe666/ZYNQ7010-7020_AD9363/tree/f2f0a422ae954a154e1929b15962e26f9cdf078d)

Zynq CLG400 + AD9363. Check PCB revision and impedance.

Лицензии и уведомления — LICENSE

Файлы CAD

- [hardware/01 ZYNQ_DDR.SchDoc](<zynq-sdr/hardware/01 ZYNQ_DDR.SchDoc>) XC7Z010
- [hardware/02 ZYNQ_PS-BANK500-501.SchDoc](<zynq-sdr/hardware/02 ZYNQ_PS-BANK500-501.SchDoc>) XC7Z010, AD9363, USB3320
- [hardware/03 ZYNQ_PL-BANK34-35.SchDoc](<zynq-sdr/hardware/03 ZYNQ_PL-BANK34-35.SchDoc>) XC7Z010
- [hardware/04 ZYNQ_BANK0.SchDoc](<zynq-sdr/hardware/04 ZYNQ_BANK0.SchDoc>) XC7Z010, AD9363, USB3320, W25Q128
- [hardware/05 POWER-SUPPLY.SchDoc](<zynq-sdr/hardware/05 POWER-SUPPLY.SchDoc>) XC7Z010, AD9363
- [hardware/06 ZYNQ_POWER.SchDoc](<zynq-sdr/hardware/06 ZYNQ_POWER.SchDoc>) XC7Z010, AD9363
- [hardware/07 AD9363.SchDoc](<zynq-sdr/hardware/07 AD9363.SchDoc>) XC7Z010, AD9363
- [hardware/08 BALUN.SchDoc](<zynq-sdr/hardware/08 BALUN.SchDoc>) XC7Z010, AD9363
- [hardware/ZYNQ7020_AD9364_V2.PcbDoc](<zynq-sdr/hardware/ZYNQ7020_AD9364_V2.PcbDoc>) XC7Z010, AD9363, USB3320, W25Q128, AD9364
- [kicad/ZYNQ7020_AD9364_V2.kicad_pcb](<zynq-sdr/kicad/ZYNQ7020_AD9364_V2.kicad_pcb>) XC7Z010, AD9363, USB3320, W25Q128
