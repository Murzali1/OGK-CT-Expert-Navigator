"""Auto-Patcher - Automatically applies code patches based on error classification."""

import re
from pathlib import Path
from typing import Dict, Optional, Tuple, List
from dataclasses import dataclass


@dataclass
class Patch:
    """Code patch representation."""
    file_path: str
    function_name: str
    old_code: str
    new_code: str
    reason: str


class AutoPatcher:
    """Automatically patches code based on error classification."""

    # Known patches by error type
    KNOWN_PATCHES = {
        'ATTRIBUTE_ERROR_DICT': {
            'description': 'Pydantic model accessed as dict instead of using getattr',
            'files': ['src/core/workflow_engine.py', 'src/api/main.py'],
        },
        'HTTP_500_LOCATION_CONTEXT': {
            'description': "LocationContextModel.get() called instead of get_attr()",
            'file': 'src/core/workflow_engine.py',
            'function': '_format_location_impression',
        },
    }

    def __init__(self, repo_root: str = "."):
        """Initialize patcher.

        Args:
            repo_root: Repository root directory
        """
        self.repo_root = Path(repo_root)

    def suggest_patch(self, error_info: Dict) -> Optional[Patch]:
        """Suggest patch based on error classification.

        Args:
            error_info: Error classification from ErrorClassifier

        Returns:
            Suggested Patch object, or None if no patch available
        """
        error_type = error_info.get('error_type')
        file_path = error_info.get('file')
        line_num = error_info.get('line')
        function_name = error_info.get('function')

        # Match against known patches
        if error_type == 'ATTRIBUTE_ERROR_DICT':
            return self._patch_pydantic_dict_access(file_path, line_num, function_name)

        if 'LocationContextModel' in error_info.get('exception_message', ''):
            return self._patch_location_context_access(file_path, line_num, function_name)

        return None

    def _patch_pydantic_dict_access(
        self,
        file_path: str,
        line_num: int,
        function_name: str
    ) -> Optional[Patch]:
        """Patch Pydantic object dict access (.get() → getattr()).

        Args:
            file_path: File path
            line_num: Line number
            function_name: Function name

        Returns:
            Patch object
        """
        if not file_path:
            return None

        try:
            file_obj = self.repo_root / file_path
            if not file_obj.exists():
                return None

            with open(file_obj, 'r', encoding='utf-8') as f:
                content = f.read()

            # Find lines with .get() calls on Pydantic objects
            pattern = r"(\w+)\.get\('([^']+)'\)"
            matches = list(re.finditer(pattern, content))

            if matches:
                match = matches[0]
                old_code = match.group(0)
                obj_name = match.group(1)
                key_name = match.group(2)

                # Create helper function if not exists
                helper_code = """def get_attr(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    else:
        return getattr(obj, key, default)"""

                new_code = f"get_attr({obj_name}, '{key_name}')"

                return Patch(
                    file_path=file_path,
                    function_name=function_name or 'unknown',
                    old_code=old_code,
                    new_code=new_code,
                    reason='Replace .get() on Pydantic object with getattr helper'
                )

        except Exception:
            pass

        return None

    def _patch_location_context_access(
        self,
        file_path: str,
        line_num: int,
        function_name: str
    ) -> Optional[Patch]:
        """Patch LocationContextModel dict access.

        Args:
            file_path: File path
            line_num: Line number
            function_name: Function name

        Returns:
            Patch object
        """
        if not file_path or 'workflow_engine' not in file_path:
            return None

        return Patch(
            file_path=file_path,
            function_name=function_name or '_format_location_impression',
            old_code="location_ctx.get('key')",
            new_code="get_attr(location_ctx, 'key')",
            reason='LocationContextModel dict access fix - use get_attr helper'
        )

    def apply_patch(self, patch: Patch, dry_run: bool = False) -> bool:
        """Apply patch to file.

        Args:
            patch: Patch object to apply
            dry_run: If True, don't actually write changes

        Returns:
            True if patch applied successfully
        """
        try:
            file_obj = self.repo_root / patch.file_path
            if not file_obj.exists():
                print(f"❌ Patch file not found: {patch.file_path}")
                return False

            with open(file_obj, 'r', encoding='utf-8') as f:
                content = f.read()

            # Check if patch old_code exists
            if patch.old_code not in content:
                print(f"⚠️  Patch old_code not found in {patch.file_path}")
                print(f"    Looking for: {patch.old_code}")
                return False

            # Apply patch
            new_content = content.replace(patch.old_code, patch.new_code, 1)

            if not dry_run:
                with open(file_obj, 'w', encoding='utf-8') as f:
                    f.write(new_content)

                print(f"✅ Patch applied to {patch.file_path}")
                print(f"   Function: {patch.function_name}")
                print(f"   Reason: {patch.reason}")
                return True
            else:
                print(f"🔍 [DRY RUN] Would patch {patch.file_path}")
                return True

        except Exception as e:
            print(f"❌ Failed to apply patch: {e}")
            return False

    def save_patch_file(self, patch: Patch, case_id: str, attempt: int, output_dir: str = "clinical_qa/patches") -> Path:
        """Save patch to .diff file.

        Args:
            patch: Patch object
            case_id: Test case ID
            attempt: Attempt number
            output_dir: Output directory

        Returns:
            Path to saved patch file
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        patch_file = output_path / f"{case_id}_attempt_{attempt}.patch"

        patch_content = f"""--- {patch.file_path}
+++ {patch.file_path}
@@ Patch @@
- {patch.old_code}
+ {patch.new_code}

Reason: {patch.reason}
Function: {patch.function_name}
"""

        patch_file.write_text(patch_content, encoding='utf-8')
        return patch_file
