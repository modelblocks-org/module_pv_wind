"""Rules to used to download automatic resource files."""

if config["download_cutout"]:

    rule download_cutout:
        output:
            f"<resources>/automatic/{{shape}}_{"_".join(config["cutout_params"]["time"])}.nc",
        conda:
            "../envs/atlite.yaml"
        params:
            features=internal["cutout_features"],
        script:
            "../scripts/download_cutout.py"

    path_cutout=ancient(rules.download_cutout.output[0])

else:
    path_cutout = ancient("<cutout>")
