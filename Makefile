DEVICES := crown cronos checkers athena biscuit donut radar cannoli lidar amber

.PHONY: sync docker stage test check $(DEVICES)

sync:
	./scripts/sync.sh

docker:
	docker build -t lineage-18.1-ubuntu20:latest -f docker/lineage-18.1.Dockerfile docker/

stage:
	DEVICE=$(DEVICE) ./scripts/stage-tree.sh

$(DEVICES):
	DEVICE=$@ ./scripts/build.sh

check:
	DEVICE=$(DEVICE) ./scripts/check-image.sh

test:
	bash tests/test-stage-tree.sh
	bash tests/test-biscuit-system-update.sh
	bash tests/test-echo-system-update.sh
	bash tests/test-device-layers.sh
	python3 tests/test_lidar_kernel.py
	python3 tests/test_ci_release.py
	python3 tests/test_release_order.py
	python3 tests/test_amber_manifest.py
	python3 tests/test_amber_amp.py
	python3 tests/test_amber_stock.py
	python3 tests/test_amber_image.py
	python3 tests/test_amber_shim.py
	python3 tests/test_amber_partitions.py
	python3 tests/test_amber_recovery.py
	python3 tests/test_amber_update.py
	mkdir -p out-test && $(CC) -Wall -Werror -Isources/device/lenovo/amber/audio -o out-test/amber_amp_test \
	  tests/amber_amp_test.c sources/device/lenovo/amber/audio/amp.c && out-test/amber_amp_test
	$(CC) -Wall -Werror -Isources/device/lenovo/amber/buttons -o out-test/amber_buttons_test \
	  tests/amber_buttons_test.c sources/device/lenovo/amber/buttons/buttons.c && out-test/amber_buttons_test
	$(CC) -Wall -Werror -Isources/device/lenovo/amber/sensors -o out-test/amber_sensors_test \
	  tests/amber_sensors_test.c sources/device/lenovo/amber/sensors/convert.c -lm && out-test/amber_sensors_test
	bash tests/test-pryond.sh
