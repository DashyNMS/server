# Source and distribution notices

The Dockerfiles, container entrypoint scripts, deployment templates, installation scripts, automation and original documentation in this repository are MIT-licensed under [LICENSE](LICENSE).

Upstream [LibreNMS](https://github.com/librenms/librenms) is licensed under the GNU General Public License v3.0 or later (`GPL-3.0-or-later`). Container images and deployments built from upstream LibreNMS releases retain LibreNMS's upstream licence terms, copyright notices and source provenance.

Third-party base images, system packages and runtime dependencies included in built containers remain subject to their respective upstream licences.

The upstream release used for builds is pinned in [sources/librenms.json](sources/librenms.json) by repository, release tag and full commit SHA. The image build refuses to continue if the tag no longer points at that commit.

Each image contains the LibreNMS source tree in `/opt/librenms`, including its `LICENSE.txt`. It also carries this project's `LICENSE`, this notice, the source pin and a copy of the LibreNMS licence in `/usr/share/licenses/dashynms-server/`.
